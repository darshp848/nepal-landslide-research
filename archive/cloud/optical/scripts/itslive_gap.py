"""Added afterwards: does the target's ITS_LIVE speed depend on the time between images? (3 x 3 cells on the glacier front)"""
import os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
z = np.load(f"{ol.DATA}/itslive_fast.npz"); yr = 1970 + z["mid"] / 365.2425; dt = z["dt"]; m = lambda a: np.where(a == -32767, np.nan, a).astype("f4")
n = z["vx"].shape[1]; vx, vy = np.nanmedian(m(z["vx"]).reshape(len(yr), n, 9), 2), np.nanmedian(m(z["vy"]).reshape(len(yr), n, 9), 2); rows = []
for lo, hi in ((5, 30), (30, 60), (60, 120), (120, 250), (250, 400)):
    for y in range(2017, 2026):
        s = (dt >= lo) & (dt < hi) & (yr >= y) & (yr < y + 1); c = np.isfinite(vx[s]).sum(0); v = np.where(c >= 10, np.hypot(np.nanmedian(vx[s], 0), np.nanmedian(vy[s], 0)), np.nan)
        rows.append(dict(gap=f"{lo}-{hi} d", year=y, n=int(c[0]), target=v[0], controls_median=np.nanmedian(v[1:])))
t = pd.DataFrame(rows); t.to_csv(f"{ol.OUT}/optical_itslive_by_gap.csv", index=False, float_format="%.1f")
print(t.pivot(index="year", columns="gap", values="target").round(1).to_string()); print(t.pivot(index="year", columns="gap", values="controls_median").round(1).to_string()); print(t.pivot(index="year", columns="gap", values="n").to_string())
