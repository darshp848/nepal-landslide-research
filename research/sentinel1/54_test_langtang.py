"""Pipeline test of Rule A on the discovery case (Langtang), before anything else is opened. Not part of the evidence."""
import glob
import json
import os
import warnings

import numpy as np

import coh_lib as L

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = []
for t in (19, 121):
    d, g, m = L.load_case("_test_langtang", t)
    pl = L.Places(g["scar"], np.nan_to_num(g["dem"], nan=float(np.nanmin(g["dem"]))), g["vis"] & np.isfinite(g["dem"]), g["ice"])
    F = {os.path.basename(f)[:17]: f for f in sorted(glob.glob(f"{d}/2*.npz"))}
    M = {k: pl.mean(np.load(f)["c"] / 250.0) for k, f in F.items()}
    print(f"T{t}", "places", len(pl.rr), "scar features", {k: round(float(v[pl.r0, pl.c0]), 2) for k, v in pl.f.items()})
    doy = lambda k: (int(k[4:6]) * 30.4 + int(k[6:8]) + int(k[13:15]) * 30.4 + int(k[15:17])) / 2  # noqa: E731
    for k in F:
        oth = {}
        for q in F:
            if q[:4] != k[:4] and abs(doy(q) - doy(k)) <= 12 and (q[:4] not in oth or abs(doy(q) - doy(k)) < abs(doy(oth[q[:4]]) - doy(k))):
                oth[q[:4]] = q
        if k[:4] != "2026":
            oth = {y: q for y, q in oth.items() if y != "2026"}
        r = L.rule_a(pl, M[k], [M[q] for q in oth.values()])
        OUT.append(dict(track=t, pair=k, **{a: r.get(a) for a in ("usual", "now", "drop", "p", "matched", "as_large")}))
        print("  ", k, sorted(oth), json.dumps({a: r[a] for a in ("usual", "now", "drop", "matched", "independent", "ladder", "as_large", "p", "hit", "matched_median_drop", "why") if a in r}))
json.dump(OUT, open(L.Q / "_test_langtang" / "rule_a.json", "w"), default=float)
