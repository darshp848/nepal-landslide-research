"""Langtang scene in the holdout's units: rule v2 on the seven live pairs before the collapse. Descriptive only; the scene was used for tuning."""
import json

import numpy as np

import lib
import rule
import rule2

A = E = up = dn = 0
rows = []
for p in lib.pairs(crid=("P05023",)):
    if p["d2"] > "20260825":
        continue
    o = lib.load(p)
    T = rule.terrain(p["track"], p["file"])
    cl, lab, a, ok, thr, scat = rule2.detect(o, T)
    g2 = T["gx"].astype("f8") ** 2 + T["gy"].astype("f8") ** 2
    c = (T["gx"] * T["lx"] + T["gy"] * T["ly"] + g2 * T["lz"]) / (np.sqrt(g2 + g2 ** 2) + 1e-12)
    km = float((np.isfinite(a) & (T["slope"] >= 25) & ~T["rgi"].astype(bool)).sum() * rule2.KM2) * o["dt"] / 30.44
    al = [q for q in cl if not q["is_glacier"]]
    s = [q["sign"] * float(np.nanmedian(c[lab == q["id"]])) for q in al]
    A, E, up, dn = A + len(al), E + km, up + sum(v < -0.2 for v in s), dn + sum(v > 0.2 for v in s)
    rows.append((p["track"], p["d1"], p["d2"], len(al), round(km), sum(v > 0.2 for v in s), sum(v < -0.2 for v in s)))
    print(*rows[-1])
print(f"Langtang, 7 live pairs: {A} alerts over {E / 1000:.2f} thousand km2-months = {1000 * A / E:.1f} per 1,000; downhill {dn}, uphill {up}")
json.dump(dict(alerts=A, exposure=E / 1000, rate=1000 * A / E, downhill=dn, uphill=up, pairs=rows), open(f"{lib.D}/holdout/langtang_rate.json", "w"), indent=1, default=float)
