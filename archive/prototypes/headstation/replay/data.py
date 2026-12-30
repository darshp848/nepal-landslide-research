"""Fetch open recordings without a login and turn them into what the head station's converter would deliver.

Cache folder: environment variable HS_CACHE, default headstation/cache (never committed).
"""
import io
import os
import threading
import time
from pathlib import Path

import numpy as np
import obspy
import requests
from obspy import UTCDateTime as U

DC = {"EARTHSCOPE": "https://service.earthscope.org", "ETH": "https://eida.ethz.ch"}
CACHE = Path(os.environ.get("HS_CACHE", Path(__file__).resolve().parents[1] / "cache"))
FS = 175
VOLTS = 28.8                       # V/(m/s), 4.5 Hz geophone SM-6 with B coil, no damping resistor
STEP = 2.048 / 8 / 2**23           # volts per converter code
NOISE = 1.82e-6 / STEP             # converter noise in codes RMS (sensornode/hardware/NUMBERS.md)
F0, ZETA = 4.5, 0.56
GATE = threading.Semaphore(4)      # polite: at most four requests at a time


def get(dc, service, **p):
    for i in range(6):
        try:
            with GATE:
                q = requests.get(f"{DC[dc]}/fdsnws/{service}/1/query", params=p, timeout=300)
            if q.status_code == 200:
                return q.content
            if q.status_code in (204, 400, 401, 403, 404, 413):
                return b""
        except requests.RequestException:
            pass
        time.sleep(4 * 2**i)
    raise RuntimeError(f"{dc} did not answer")


def name(s):
    return dict(network=s["net"], station=s["sta"], location=s["loc"] or "--", channel=s["cha"])


def waveform(s, a, b):
    """Miniseed bytes of [a, b), cached."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{s['net']}.{s['sta']}.{s['loc']}.{s['cha']}_{U(a).strftime('%Y%m%dT%H%M%S')}_{int(U(b) - U(a))}.mseed"
    if not f.exists():
        data = get(s["dc"], "dataselect", **name(s), starttime=str(U(a))[:23], endtime=str(U(b))[:23])
        tmp = f.with_suffix(f".{threading.get_ident()}")
        tmp.write_bytes(data)
        tmp.rename(f)
    return f.read_bytes()


_resp = {}


def response(s, t):
    k = (s["net"], s["sta"], s["loc"], s["cha"], str(U(t).date))
    if k not in _resp:
        f = CACHE / ("resp_" + "_".join(k) + ".xml")
        if not f.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            f.write_bytes(get(s["dc"], "station", **name(s), starttime=str(U(t))[:19], endtime=str(U(t) + 60)[:19], level="response"))
        _resp[k] = obspy.read_inventory(str(f))[0][0][0].response
    return _resp[k]


def velocity_codes(s, a, seconds, pad=120, rng=None):
    """Converter codes at 175 a second for [a, a + seconds), and for each second whether data were there."""
    a = U(a)
    raw = waveform(s, a - pad, a + seconds + pad)
    total = seconds + 2 * pad
    good = np.zeros(total, bool)
    st = obspy.read(io.BytesIO(raw)) if len(raw) > 512 else obspy.Stream()
    if not len(st):
        return None, good[pad:-pad]
    fs = int(round(max(t.stats.sampling_rate for t in st)))
    x = np.zeros(total * fs)
    have = np.zeros(total * fs, bool)
    for t in st:
        if round(t.stats.sampling_rate) != fs or t.stats.npts < 5 * fs:
            continue
        i = int(round((t.stats.starttime - (a - pad)) * fs))
        d = t.data.astype(float)
        lo, hi = max(0, -i), min(len(d), len(x) - i)
        if hi - lo < 5 * fs:
            continue
        d = d[lo:hi]
        # Two seconds of fade at both ends, so that a gap does not look like a knock.
        w = np.ones(len(d))
        w[:2 * fs] = np.linspace(0, 1, 2 * fs)
        w[-2 * fs:] = np.linspace(1, 0, 2 * fs)
        x[i + lo:i + hi] = (d - np.median(d)) * w
        have[i + lo:i + hi] = True
    good = have.reshape(total, fs).mean(axis=1) > 0.99
    f = np.arange(len(x) // 2 + 1) / total
    grid = np.concatenate([[1e-3], np.geomspace(0.01, fs / 2, 3000)])
    h = np.abs(response(s, a).get_evalresp_response_for_frequencies(grid, output="VEL"))
    phase = np.unwrap(np.angle(response(s, a).get_evalresp_response_for_frequencies(grid, output="VEL")))
    floor = np.interp(0.3, grid, h)             # do not blow up what the instrument hardly recorded
    inverse = np.exp(-1j * np.interp(f, grid, phase)) / np.maximum(np.interp(f, grid, h), floor)
    top = 0.9 * fs / 2                          # the makers' filters fall off here
    inverse[f > top] = 0
    z = 2j * np.pi * f
    w0 = 2 * np.pi * F0
    geophone = z**2 / (z**2 + 2 * ZETA * w0 * z + w0**2) * VOLTS / STEP
    X = np.fft.rfft(x) * inverse * geophone
    n = total * FS
    Y = np.zeros(n // 2 + 1, complex)
    m = min(len(X), len(Y))
    Y[:m] = X[:m]
    y = np.fft.irfft(Y, n) * FS / fs
    y = y[pad * FS:(pad + seconds) * FS]
    y += (rng or np.random.default_rng(1)).normal(0, NOISE, len(y))
    return np.clip(np.round(y), -8388608, 8388607).astype("<i4"), good[pad:-pad]
