"""EXPLORATORY check (written 23 Dec 2026 20:0x, after the frozen offsets were opened): are the offsets at the source real?
1. Per-point closure: only points good in every single pair AND in the long pair, sum of singles against the direct pair.
2. Rock points sorted by the ice share of their neighbourhood (does the rock value come from ice under the chip?).
3. How bimodal the source is, and how often a control point shows an equally large value at the same SNR (false-lock rate).
Uses the frozen cleaning step (15_offset_scan.clean). Usage: 20_src_points.py [folder]   folder = offmap or small/offmap"""
import importlib
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

import rule
from s1 import D

S = importlib.import_module("15_offset_scan")
T = S.T
folder = D / (sys.argv[1] if len(sys.argv) > 1 else "offmap")
src, vis = T["src"] >= .5, T["vis19"] >= .5
ice = T["rgi"] >= .5
near = ndi.uniform_filter(T["rgi"].astype("f8"), size=5)  # ice share within about 200 m, the half-length of a chip
R = {}
for f in sorted(folder.glob("T019_2*.npz")):
    if "inj" in f.stem:
        continue
    R[f.stem[5:]] = S.clean(f)
print(folder.name, "source cells visible", int((src & vis).sum()), "rock", int((src & vis & ~ice).sum()),
      "rock with < 10 % ice nearby", int((src & vis & ~ice & (near < .1)).sum()))
far = (T["dist"] > 1500) & vis & (T["slope"] >= 25) & ~ice
for p, (rg, az, snr) in R.items():
    v = np.isfinite(rg)
    a = src & vis
    big = [float(np.mean(np.abs(rg[far & v & (snr >= lo) & (snr < hi)]) > .5)) for lo, hi in ((4, 5), (5, 6), (6, 99))]
    print(f"{p}  kept {int((a & v).sum())}; far rock share with |offset| > 0.5 m at SNR 4-5, 5-6, >6: " + " ".join(f"{b:.3f}" for b in big))
    for nm, m in (("ice", a & ice), ("rock, ice nearby >= 0.3", a & ~ice & (near >= .3)), ("rock, 0.1 to 0.3", a & ~ice & (near >= .1) & (near < .3)),
                  ("rock, < 0.1", a & ~ice & (near < .1))):
        q = rg[m & v]
        if len(q):
            print(f"   {nm:24s} n {len(q):3d} of {int(m.sum()):3d}  median {np.median(q):+.3f}  quartiles {np.percentile(q, 25):+.2f} {np.percentile(q, 75):+.2f}"
                  f"  share > 0.5 m {np.mean(q > .5):.2f}  median SNR {np.median(snr[m & v]):.1f}")
for long, parts in (("20260707_20260824", ["20260707_20260719", "20260719_20260731", "20260731_20260812", "20260812_20260824"]),
                    ("20260719_20260824", ["20260719_20260731", "20260731_20260812", "20260812_20260824"])):
    if long not in R or any(p not in R for p in parts):
        continue
    s = sum(R[p][0] for p in parts)
    d = R[long][0] - s
    for nm, m in (("source", src), ("source ice", src & ice), ("source rock", src & ~ice), ("far rock", far), ("far ice", (T["dist"] > 1500) & vis & ice)):
        q = m & np.isfinite(d)
        if q.sum():
            print(f"closure {long} {nm:12s} n {int(q.sum()):4d}  sum of singles {np.median(s[q]):+.2f}  direct {np.median(R[long][0][q]):+.2f}"
                  f"  median misfit {np.median(d[q]):+.2f}  robust sd {1.4826 * np.median(np.abs(d[q] - np.median(d[q]))):.2f}")
