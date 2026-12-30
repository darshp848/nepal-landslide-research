"""Same source, other summers: frozen offset map, then the frozen source-against-controls value (15_offset_scan.clean, controls.stat) and the
exploratory speckle-only summed value of 25_equal_test.py. Prints one line per pair and appends to other_summers.csv.
Usage: 27_other_summers.py track A:B [A:B ...]"""
import csv
import importlib
import sys

import numpy as np

import controls
from s1 import D

M, S = importlib.import_module("13_offmap"), importlib.import_module("15_offset_scan")
tr = int(sys.argv[1])
for pair in sys.argv[2:]:
    M.main(tr, pair)
    stem = f"T{tr:03d}_{pair.replace(':', '_')}"
    rg = S.clean(D / "offmap" / f"{stem}.npz")[0]
    r = dict(pair=stem)
    for part in ("rock", "ice"):
        s, c = controls.stat(rg, tr, np.median, part, min_cells=S.MIN)
        c = c[np.isfinite(c)]
        n, _ = controls.stat(np.where(np.isfinite(rg), 1.0, np.nan), tr, np.sum, part, min_cells=1)
        md, sd = (np.median(c), 1.4826 * np.median(np.abs(c - np.median(c)))) if len(c) > 5 else (np.nan, np.nan)
        r.update({f"{part}_m": round(float(s - md), 3), f"{part}_smallest_detectable_m": round(3 * float(sd), 3), f"{part}_points": 0 if np.isnan(n) else int(n),
                  f"{part}_detected": bool(abs(s - md) > 3 * sd)})
    print(r, flush=True)
    fn = D / "other_summers.csv"
    new = not fn.exists()
    with open(fn, "a", newline="") as f:
        w = csv.DictWriter(f, r.keys())
        if new:
            w.writeheader()
        w.writerow(r)
