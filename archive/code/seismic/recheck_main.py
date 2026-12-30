"""Independent recheck of two seismic claims, written without the track's own code (its rule text was read).

1. How old is the newest open sample at NK.KKN and IO.EVN right now?
2. 26 Aug 2026: count events whose 2-8 Hz envelope rises at KKN and 21.8 +- 4 s later at EVN, 00:51:10 to 02:51:10 UTC.
Small requests to the open EarthScope service only; no login.
"""
import io
import warnings

import numpy as np
import obspy
import requests
from obspy import UTCDateTime as T
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfiltfilt

warnings.filterwarnings("ignore")
URL = "https://service.iris.edu/fdsnws/dataselect/1/query"


def get(net, sta, cha, a, b):
    r = requests.get(URL, params=dict(net=net, sta=sta, loc="--", cha=cha, start=str(a)[:19], end=str(b)[:19], nodata="204"), timeout=90)
    return obspy.read(io.BytesIO(r.content)) if r.status_code == 200 and r.content else None


for sta, args in (("KKN", ("NK", "KKN", "BHZ")), ("EVN", ("IO", "EVN", "HHZ"))):
    now = T()
    st = get(*args, now - 1800, now + 60)
    print(sta, "newest sample:", "none in the last 30 min" if st is None else "%.0f s old" % (T() - max(t.stats.endtime for t in st)))

a, b = T("2026-08-26T00:00:00"), T("2026-08-26T03:00:00")
DT = 0.5


def envelope(net, sta, cha):
    st = get(net, sta, cha, a - 900, b)
    st.merge(method=1, fill_value="interpolate")
    tr = st[0]
    fs = tr.stats.sampling_rate
    x = tr.data.astype(float) - np.mean(tr.data)
    x = sosfiltfilt(butter(4, [2, 8], "band", fs=fs, output="sos"), x)
    n = int(fs * DT)
    e = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    e = uniform_filter1d(e, 6)
    w = int(600 / DT)
    base = np.array([np.median(e[max(0, i - w):i]) if i > 200 else np.nan for i in range(len(e))])
    off = int(round((a - tr.stats.starttime) / DT))
    return (e / base)[off:]


K, E = envelope("NK", "KKN", "BHZ"), envelope("IO", "EVN", "HHZ")


def events(lag, thr=3.0, width=4.0):
    lo, hi = int((lag - width) / DT), int((lag + width) / DT)
    n = min(len(K), len(E))
    s = np.full(n, -1.0)
    for i in range(max(0, -lo), n - max(0, hi)):
        s[i] = min(K[i], np.nanmax(E[i + lo:i + hi + 1]))
    out = []
    for i in np.argsort(-s):
        if s[i] < thr:
            break
        if all(abs(i - j) * DT >= 20 for j, _ in out):
            out.append((i, s[i]))
    return sorted((i * DT, v) for i, v in out)


t0 = T("2026-08-26T02:52:10") - a
ev = [e for e in events(21.8) if t0 - 7260 <= e[0] <= t0 - 60]
print("events at the expected delay, last 2 h:", len(ev), [("%02d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60), round(v, 1)) for t, v in ev])
other = [len([e for e in events(g) if t0 - 7260 <= e[0] <= t0 - 60]) for g in range(-600, 601, 40) if abs(g - 21.8) > 12]
print("same count at %d wrong delays: median %.0f, max %d" % (len(other), np.median(other), max(other)))
for thr in (2.5, 3.5, 4.0):
    print("threshold", thr, ":", len([e for e in events(21.8, thr) if t0 - 7260 <= e[0] <= t0 - 60]))
