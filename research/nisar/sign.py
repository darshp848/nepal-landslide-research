"""Empirical sign check: on coherent glacier ice the phase anomaly must follow downslope flow.
e = LOS range increase per metre of downslope surface motion. Regress anomaly on e: slope > 0 means positive phase = away."""
import numpy as np

import lib
import rule

tot = []
for p in lib.pairs("098", crid=("X05026",)):
    o = lib.load(p, blind=True)
    T = rule.terrain("098", p["file"])
    a, ok, _ = rule.anomaly(o, T, dict(rule.PAR, Cmin=0.5))
    gx, gy = T["gx"], T["gy"]
    s = np.hypot(gx, gy) + 1e-6
    d = np.stack([-gx / s, -gy / s, -s]) / np.sqrt(1 + s ** 2)  # downslope unit vector, east north up
    e = -(d[0] * T["lx"] + d[1] * T["ly"] + d[2] * T["lz"])
    for nm, q in (("glacier", T["rgi"]), ("steep rock", ~T["rgi"] & (T["slope"] > 25) & (T["h"] > 4500))):
        q = q & np.isfinite(a) & (np.abs(a) < 6)
        if q.sum() < 200:
            continue
        k = (a[q] * e[q]).sum() / (e[q] ** 2).sum()
        # block bootstrap on 1 km tiles
        r, c = np.where(q)
        b = (r // 12) * 100 + c // 12
        ub = np.unique(b)
        num, den = np.bincount(b, a[q] * e[q]), np.bincount(b, e[q] ** 2)
        rng = np.random.default_rng(0)
        bs = [num[i].sum() / den[i].sum() for i in (rng.choice(ub, len(ub)) for _ in range(300))]
        hi, lo = a[q][e[q] > 0.5], a[q][e[q] < 0]
        print(f"{p['d1']}-{p['d2']} {nm:10s} n={q.sum():6d} downslope rate {k:+.2f} +- {np.std(bs):.2f} cm/12 d | median a where e>0.5 "
              f"{np.median(hi) if len(hi) else np.nan:+.2f}, e<0 {np.median(lo) if len(lo) else np.nan:+.2f}")
        if nm == "glacier":
            tot.append((k, np.std(bs)))
t = np.array(tot)
w = 1 / t[:, 1] ** 2
print("weighted glacier mean", (t[:, 0] * w).sum() / w.sum(), "+-", w.sum() ** -0.5, "positive pairs", (t[:, 0] > 0).sum(), "of", len(t))
