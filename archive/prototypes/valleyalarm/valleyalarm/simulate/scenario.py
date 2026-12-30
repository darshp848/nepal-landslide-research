"""Put events into background for a whole network. SIMULATED."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import resample_poly

from ..arrivals import table_minutes
from ..geo import azimuth_deg, dist_km
from ..magnitude import pgv_from_ml
from . import noise as N
from . import sources as S


@dataclass
class Event:
    t: float                     # seconds after the start of the traces
    source: object               # Landslide, Earthquake or Teleseism
    lat: float = 0.0
    lon: float = 0.0
    zone: str | None = None      # valley that the flow follows, None = no flow
    speed_factor: float = 1.0    # true travel time / table travel time


# long- and short-period noise in nm/s. Between the levels measured at EVN and KKN, May-July 2026.
def random_levels(net, rng):
    return {s.code: (float(np.exp(rng.uniform(np.log(12), np.log(130)))), float(np.exp(rng.uniform(np.log(10), np.log(40))))) for s in net.stations}


def signal(ev: Event, lat, lon, net, fs, rng, n_s=900):
    """Clean ground velocity of one event at one station, starting at the origin time."""
    if isinstance(ev.source, S.Teleseism):
        x = (lon - net.centre[1]) * S.KM_PER_DEG * np.cos(np.radians(net.centre[0]))
        lp = S.teleseism_lp(ev.source, x, (lat - net.centre[0]) * S.KM_PER_DEG)
        return resample_poly(lp, int(fs), 1)
    d, az = float(dist_km(ev.lat, ev.lon, lat, lon)), float(azimuth_deg(ev.lat, ev.lon, lat, lon))
    slide = isinstance(ev.source, S.Landslide)
    lp = (S.landslide_lp if slide else S.earthquake_lp)(ev.source, d, az, n_s)
    hf = (S.landslide_hf if slide else S.earthquake_hf)(ev.source, d, n_s, fs, rng)
    return resample_poly(lp, int(fs), 1) + hf


def traces(net, n_s, fs, events, rng, levels=None, with_noise=True, **noise_kw):
    """dict station code -> velocity in m/s, n_s seconds at fs."""
    out = {}
    levels = levels or random_levels(net, rng)
    n = int(n_s * fs)
    for s in net.stations:
        x = N.station_noise(n_s, fs, *levels[s.code], rng, **noise_kw) if with_noise else np.zeros(n)
        for ev in events:
            i = int(round(ev.t * fs))
            if i >= n:
                continue
            y = signal(ev, s.lat, s.lon, net, fs, rng)[:n - i]
            x[i:i + y.size] += y
        out[s.code] = x
    return out


def valley(net, places, n_s, events, rng, bursts_per_day=5.0, p_destroyed=0.3):
    """1 value per second for each valley sensor, and the true arrival times.

    geophone: shaking relative to its own quiet level, about 1. stage: water level in metres.
    """
    out, truth = {}, {}
    zones = {z.code: z for z in net.zones}
    t = np.arange(n_s, dtype=float)
    for v in net.valley_sensors:
        truth[v.code] = []
        z = zones[v.zone]
        if v.kind == "heartbeat":
            x = np.where(t % v.interval_s == int(rng.integers(0, int(v.interval_s))), 0.0, np.nan)
            for ev in events:
                if ev.zone == v.zone:
                    ta = ev.t + 60 * ev.speed_factor * table_minutes(v.zone, v.km, places)
                    truth[v.code].append(ta)
                    if rng.random() < p_destroyed:
                        x[t > ta] = np.nan
            out[v.code] = x
            continue
        if v.kind == "geophone":
            x = rng.gamma(25, 1 / 25, n_s) * np.exp(0.3 * np.sin(2 * np.pi * (t / 86400 + rng.random())))
        else:
            x = 2.0 + 0.02 * rng.standard_normal(n_s) + 0.3 * np.sin(2 * np.pi * (t / 86400 + rng.random()))
        for _ in range(rng.poisson(bursts_per_day * n_s / 86400)):
            i, k = int(rng.uniform(0, n_s)), int(rng.uniform(3, 15))
            x[i:i + k] += rng.uniform(3, 20) if v.kind == "geophone" else rng.uniform(-0.3, 0.3)
        for ev in events:
            if isinstance(ev.source, S.Teleseism):
                continue
            if v.kind == "geophone":        # the collapse or earthquake itself shakes the valley sensor too
                slide = isinstance(ev.source, S.Landslide)
                r = max(float(dist_km(ev.lat, ev.lon, z.lat, z.lon)) + v.km * 0.7, 2.0)
                ml = ev.source.ml_hf if slide else ev.source.ml
                peak = pgv_from_ml(ml, r) / 1e-6 / 2.5              # quiet level of 1 um/s beside a river. ASSUMED
                a = t - ev.t - r / 3.3
                dur = 1.6 * ev.source.duration if slide else 10 + 0.1 * r
                x = np.hypot(x, peak * np.where(a < 0, 0, np.minimum(1, a / (dur / 3)) * np.exp(-np.clip(a - dur / 3, 0, None) / (dur / 2))))
            if ev.zone == v.zone:
                ta = ev.t + 60 * ev.speed_factor * table_minutes(v.zone, v.km, places)
                truth[v.code].append(ta)
                a = t - ta
                rise, length = rng.uniform(15, 45), rng.uniform(600, 1800)
                shape = np.where(a < 0, 0, np.minimum(1, a / rise) * np.exp(-np.clip(a - rise, 0, None) / length))
                x = np.hypot(x, rng.uniform(10, 80) * shape) if v.kind == "geophone" else x + rng.uniform(2, 10) * shape
                if rng.random() < p_destroyed:
                    x[a > 60] = np.nan
        out[v.code] = x
    return out, truth
