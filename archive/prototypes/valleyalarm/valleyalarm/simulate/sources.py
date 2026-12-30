"""Simulated ground motion from collapses, earthquakes and distant earthquakes.

SIMULATED. Long periods (above about 2 s) use full wave physics: Green's functions for the ak135f Earth model
from the EarthScope Syngine service. Short periods (3-8 Hz) are shaped noise scaled by a published magnitude
formula, because no 1-D Earth model predicts them. Every assumed number is marked ASSUMED.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

import numpy as np
from scipy.signal import butter, sosfilt

from ..magnitude import HF_CENTRE_HZ, ml_from_pgv, pgv_from_ml  # noqa: F401

KM_PER_DEG = 111.19
ROCK_DENSITY = 2500.0       # kg/m3, rock with some ice and voids. ASSUMED
ACCEL = 1 / 0.54            # m/s2: peak force / mass, Ekstrom & Stark 2013, doi:10.1126/science.1232887
V_P, V_S, V_LG = 6.0, 3.5, 3.3   # km/s, crustal averages. ASSUMED
V_SLIDE_HF = 5.0                 # km/s, short-period shaking of real slides (development set: 4.7-5.5)


@lru_cache(None)
def _pack():
    with resources.files("valleyalarm").joinpath("data/greens.npz").open("rb") as f:
        z = np.load(f)
        return {k: z[k] for k in z.files}


def greens(name):
    return _pack()[name]


def near_km():
    return _pack()["near_deg"] * KM_PER_DEG


def _near(name, dist_km):
    """Green's function at a distance: nearest one in the table, shifted in time and scaled for the difference."""
    g, km = greens(name), near_km()
    i = int(np.argmin(np.abs(np.log(km / max(dist_km, 3.0)))))
    v = g[i].astype(float)
    shift = (dist_km - km[i]) / V_LG
    t = np.arange(v.size, dtype=float)
    return np.interp(t - shift, t, v, left=0.0, right=0.0) * (km[i] / max(dist_km, 3.0)) ** 0.8


def _from_origin(v, n):
    """Drop the 20 s that the table keeps before the origin and pad to n seconds."""
    k = int(-_pack()["t0"])
    v = v[k:k + n]
    return np.r_[v, np.zeros(n - v.size)] if v.size < n else v


# ---- collapse ------------------------------------------------------------------------------------------------
@dataclass
class Landslide:
    volume: float            # m3
    f_up: np.ndarray         # N, force on the ground, up, 1 value per second
    f_h: np.ndarray          # N, along the direction of travel
    azimuth: float           # degrees, direction of travel
    f_max: float
    duration: float
    ml_hf: float             # local magnitude its short-period shaking would be given


def landslide(volume, rng) -> Landslide:
    """Block that speeds up on a steep slope and brakes on a gentle one (one push, one opposite pull)."""
    mass = volume * ROCK_DENSITY
    accel = ACCEL * np.exp(rng.normal(0, 0.35))                             # scatter ASSUMED
    f_max = mass * accel
    travel = 800 * (volume / 10e6) ** 0.25 * np.exp(rng.normal(0, 0.3))     # m, centre of mass. ASSUMED
    total = np.sqrt(2 * np.pi * travel / accel)
    split = rng.uniform(0.35, 0.6)                                          # ASSUMED
    t1, t2 = total * split, total * (1 - split)
    a1, a2 = (1.0, t1 / t2) if t1 <= t2 else (t2 / t1, 1.0)                 # equal and opposite impulses
    t = np.arange(0, int(np.ceil(total)) + 1.0)
    push = np.where(t < t1, a1 * np.sin(np.pi * t / t1), 0.0)
    pull = np.where(t >= t1, -a2 * np.sin(np.pi * np.clip(t - t1, 0, t2) / t2), 0.0)
    d1, d2 = np.radians(rng.uniform(30, 45)), np.radians(rng.uniform(5, 25))    # slope angles. ASSUMED
    f_up = f_max * (push * np.sin(d1) + pull * np.sin(d2))      # unloading lifts the ground first
    f_h = -f_max * (push * np.cos(d1) + pull * np.cos(d2))      # ground is pushed backwards first
    f_h -= f_h.sum() / f_h.size                                 # rounding to whole seconds leaves a trace
    # Short periods: ten real slides (development set) measured with our own 3-8 Hz scale gave 2.0 +- 0.6. Trend ASSUMED.
    ml = 2.0 + 0.7 * np.log10(volume / 50e6) + rng.normal(0, 0.6)
    return Landslide(volume, f_up, f_h, rng.uniform(0, 360), f_max, total, float(ml))


def landslide_lp(s: Landslide, dist_km, az_deg, n):
    """Vertical velocity in m/s, 1 sample/s from the origin, at a station in direction az_deg."""
    c = np.cos(np.radians(az_deg - s.azimuth))
    v = np.convolve(_near("near_Fz", dist_km), s.f_up / 1e12) + np.convolve(_near("near_Fh", dist_km), s.f_h * c / 1e12)
    return _from_origin(v, n)


# ---- short periods -------------------------------------------------------------------------------------------
def _shaped_noise(env, fs, rng):
    hi = min(8.0, 0.45 * fs)
    sos = butter(3, (3.0, hi), btype="band", fs=fs, output="sos")
    x = sosfilt(sos, rng.standard_normal(env.size + int(20 * fs)))[int(20 * fs):]
    return x / x.std() * env / 3.0          # peak of such noise is about 3 standard deviations


def landslide_hf(s: Landslide, dist_km, n, fs, rng):
    """Emergent: grows while the mass moves, no clear onset, long tail."""
    t = np.arange(int(n * fs)) / fs - dist_km / V_SLIDE_HF
    rise, length = 0.5 * s.duration, 1.6 * s.duration + 0.1 * dist_km       # ASSUMED
    env = np.where(t < 0, 0, np.where(t < rise, (np.clip(t, 0, None) / rise) ** 1.5,
                                      np.exp(-np.clip(t - rise, 0, None) / (length - rise) * 2)))
    return _shaped_noise(env * pgv_from_ml(s.ml_hf, dist_km), fs, rng)


# ---- earthquakes ---------------------------------------------------------------------------------------------
@dataclass
class Earthquake:
    mw: float
    depth: float
    strike: float
    dip: float
    rake: float
    ml: float


def earthquake(mw, depth, rng) -> Earthquake:
    """Himalayan mix: half thrust, rest strike-slip and normal. ASSUMED."""
    kind = rng.random()
    rake = 90 if kind < 0.5 else (0 if kind < 0.8 else -90)
    return Earthquake(mw, depth, rng.uniform(0, 360), rng.uniform(15, 80), rake + rng.normal(0, 15),
                      mw - 0.45 + rng.normal(0, 0.3))      # real earthquakes of the development set on the same scale


def _moment_tensor(strike, dip, rake):
    """Unit moment tensor in the receiver frame: strike is measured from the direction of the receiver."""
    s, d, r = np.radians([strike, dip, rake])
    # Aki & Richards, x towards receiver, y to its right, z down
    mxx = -(np.sin(d) * np.cos(r) * np.sin(2 * s) + np.sin(2 * d) * np.sin(r) * np.sin(s) ** 2)
    myy = np.sin(d) * np.cos(r) * np.sin(2 * s) - np.sin(2 * d) * np.sin(r) * np.cos(s) ** 2
    mzz = np.sin(2 * d) * np.sin(r)
    mxz = -(np.cos(d) * np.cos(r) * np.cos(s) + np.cos(2 * d) * np.sin(r) * np.sin(s))
    return dict(Mrr=mzz, Mtt=myy, Mpp=mxx, Mrp=-mxz)


def earthquake_lp(q: Earthquake, dist_km, az_deg, n):
    z = 10 if q.depth < 20 else 30
    m0 = 10 ** (1.5 * q.mw + 9.1)
    m = _moment_tensor(q.strike - az_deg, q.dip, q.rake)
    v = sum(c * m0 / 1e16 * _near(f"near_{k}_{z}", dist_km) for k, c in m.items())
    rise = max(1, int(round(10 ** (0.5 * (q.mw - 6.0)) * 6)))       # source duration, about 6 s at M6. ASSUMED
    if rise > 1:
        v = np.convolve(v, np.ones(rise) / rise)
    return _from_origin(v, n)


def earthquake_hf(q: Earthquake, dist_km, n, fs, rng):
    """Sharp P, sharper S, then a decaying tail."""
    r = np.hypot(dist_km, q.depth)
    t = np.arange(int(n * fs)) / fs
    tp, ts = r / V_P, r / V_S
    tail = 8 + 0.12 * r                                                      # s. ASSUMED
    p = np.where(t >= tp, 0.25 * np.exp(-np.clip(t - tp, 0, None) / tail), 0)
    s = np.where(t >= ts, np.exp(-np.clip(t - ts, 0, None) / tail), 0)
    return _shaped_noise(np.hypot(p, s) * pgv_from_ml(q.ml, r), fs, rng)


# ---- distant earthquakes -------------------------------------------------------------------------------------
@dataclass
class Teleseism:
    mw: float
    deg: int
    azimuth: float           # direction from the network towards the earthquake
    mech: tuple


def teleseism(mw, deg, rng) -> Teleseism:
    return Teleseism(mw, deg, rng.uniform(0, 360), (rng.uniform(0, 360), rng.uniform(10, 80), rng.uniform(-90, 90)))


def teleseism_lp(t: Teleseism, x_km, y_km):
    """Vertical velocity at a station x km east and y km north of the network centre, 1 sample/s from the origin."""
    away = -(x_km * np.sin(np.radians(t.azimuth)) + y_km * np.cos(np.radians(t.azimuth)))
    off, g = _pack()["tele_off_deg"], _pack()
    want = np.clip(6.0 + away / KM_PER_DEG, off[0], off[-1])
    i = int(np.argmin(np.abs(off - want)))
    m0 = 10 ** (1.5 * t.mw + 9.1)
    v = sum(c * m0 / 1e16 * g[f"tele{t.deg}_{k}"][i] * float(g[f"tele{t.deg}_{k}_scale"])
            for k, c in _moment_tensor(*t.mech).items())
    rise = max(1, int(round(10 ** (0.5 * (t.mw - 6.0)) * 6 / 2)))
    v = np.convolve(v, np.ones(rise) / rise)[:v.size]
    s = np.arange(2 * v.size, dtype=float)
    return np.interp(s - (want - off[i]) * KM_PER_DEG / 3.6, 2 * np.arange(v.size) + 0.5, v, left=0.0, right=0.0)
