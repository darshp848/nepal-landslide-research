"""Fit the simple amplitude and onset laws used for locating and sizing. SIMULATED sources only.

Prints the numbers that are stored in valleyalarm/data/rule.json under "laws".
"""
import numpy as np
from scipy.signal import resample_poly

from valleyalarm.config import load_rule
from valleyalarm.engine import _pick
from valleyalarm.features import StationFeatures
from valleyalarm.simulate import sources as S

RULE = load_rule()
P = RULE.pick
rng = np.random.default_rng(20260501)
rows, eq = [], []


def features(lp, hf=0.0):
    f = StationFeatures(20.0, RULE.features)
    f.push(0, np.r_[np.zeros(6000), resample_poly(lp, 20, 1) + hf])
    return {c: np.nan_to_num(f.col(c))[300:] for c in ("lp_env", "hf_env")}


def start(env, noise, on, off, rise):
    r = _pick(np.hypot(env, noise), np.full(env.size, noise), np.ones(env.size, bool), on, off, rise, 0)
    return np.nan if r is None else r[0]


for _ in range(1000):
    d, az = np.exp(rng.uniform(np.log(10), np.log(450))), rng.uniform(0, 360)
    s = S.landslide(np.exp(rng.uniform(np.log(3e6), np.log(200e6))), rng)
    e = features(S.landslide_lp(s, d, az, 400), S.landslide_hf(s, d, 400, 20, rng))
    quiet = np.r_[np.zeros(60), e["lp_env"]], np.r_[np.zeros(60), e["hf_env"]]
    rows.append((np.log10(s.f_max), d, np.log10(e["lp_env"].max()), start(quiet[0], rng.uniform(5e-9, 1.2e-7), P.lp_on, P.lp_off, P.lp_rise) - 60,
                 start(quiet[1], rng.uniform(3e-9, 2e-7), P.hf_on, P.hf_off, P.hf_rise) - 60))
    q = S.earthquake(rng.uniform(3.8, 6.2), rng.choice([10, 30]), rng)
    eq.append((q.mw, d, np.log10(features(S.earthquake_lp(q, d, az, 400))["lp_env"].max())))
r = np.array(rows)
A = np.c_[np.ones(len(r)), np.log10(r[:, 1]), r[:, 1]]
y = r[:, 2] - r[:, 0]
c = np.linalg.lstsq(A, y, rcond=None)[0]
print("log10(A_lp) = log10(F) + %.3f + %.3f log10(d) + %.5f d   scatter %.2f" % (*c, (y - A @ c).std()))
for k, name, speeds in ((3, "lp", (3.0, 3.3, 3.6, 4.0)), (4, "hf", (4.0, 4.7, 5.0, 5.5))):
    ok = np.isfinite(r[:, k]) & (r[:, 1] < 300)
    for v in speeds:
        x = r[ok, k] - r[ok, 1] / v
        print("%s start delay for v=%.1f: median %.1f s, half-spread %.1f s, n=%d" % (name, v, np.median(x), np.subtract(*np.percentile(x, [84, 16])) / 2, ok.sum()))
e = np.array(eq)
feq = e[:, 2] - np.c_[np.ones(len(e)), np.log10(e[:, 1]), e[:, 1]] @ c      # force a slide would need
a = np.median(e[:, 0] - feq / 1.5)
print("M_lp = log10(F)/1.5 + %.2f   scatter %.2f" % (a, (e[:, 0] - feq / 1.5 - a).std()))
