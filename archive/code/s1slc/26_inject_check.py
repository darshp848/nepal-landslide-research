"""Check of sign, scale and sensitivity: add a known +0.30 m range shift (away from the satellite) to the later image of a quiet pair and
run the frozen offset map again. Reports what comes back on the source rock, source ice and far rock, frozen rule (SNR >= 4)."""
import importlib
import sys

import numpy as np

from s1 import D

M = importlib.import_module("13_offmap")
S = importlib.import_module("15_offset_scan")
T = S.T
tr, pair, d = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
M.main(tr, pair, d)
stem = f"T{tr:03d}_{pair.replace(':', '_')}"
a, b = np.load(D / "offmap" / f"{stem}.npz"), np.load(D / "offmap" / f"{stem}_inj{d:g}.npz")
vis = T[f"vis{tr}"] >= .5
ok = vis & (a["snr"] >= 4) & (b["snr"] >= 4) & np.isfinite(a["rg"]) & np.isfinite(b["rg"])
for nm, m in (("source rock", (T["src"] >= .5) & (T["rgi"] < .5)), ("source ice", (T["src"] >= .5) & (T["rgi"] >= .5)), ("far rock", (T["dist"] > 1500) & (T["rgi"] < .5))):
    q = m & ok
    e = (b["rg"] - a["rg"])[q]
    print(f"{stem} injected {d:+.2f} m, {nm}: n {q.sum()}, came back {np.median(e):+.3f} m, middle 90 % {np.percentile(e, 5):+.3f} to {np.percentile(e, 95):+.3f}")
