"""How fragile is the flag? Sweep the frozen thresholds one grid step at a time (post hoc, reported as such)."""
import itertools

import numpy as np

import lib
import rule

best = {}
for p in lib.pairs("098"):
    if "20260601" <= p["d1"] and p["d2"] <= "20260819":
        best[p["d1"]] = p
res = []
for d, p in sorted(best.items()):
    o = lib.load(p)
    T = rule.terrain("098", p["file"])
    src = lib.source_mask(o["x80"], o["y80"])
    print("\n", p["d1"], p["d2"])
    for cm in (0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
        par = dict(rule.PAR, Cmin=cm)
        a, ok, _ = rule.anomaly(o, T, par)
        row = []
        for amin, t in itertools.product((0.06, 0.10, 0.15, 0.20), (1.5, 2.0, 3.0)):
            q = dict(par, amin_km2=amin)
            c, lab = rule.clusters(a, T, t, q)
            s = [k for k in c if ((lab == k["id"]) & src).sum() * rule.KM2 >= 0.05]
            n = sum(not k["is_glacier"] for k in c)
            rk = 1 + sum(k["score"] > max(x["score"] for x in s) for k in c) if s else None
            row.append(f"{'#%d' % rk if s else '--'}/{n}")
        print(f"  Cmin {cm:.2f} usable {(ok & src).sum() / src.sum():.2f} | amin .06/.10/.15/.20 x T 1.5,2,3:", " ".join(row))
