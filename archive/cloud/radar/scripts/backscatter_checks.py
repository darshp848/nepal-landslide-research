"""Checks added after the preregistered test (labelled as such in the report): refined outline, non-overlapping controls,
June-August window, single worst pass, all series together."""
import os

import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.features import geometry_mask

import backscatter as B
import controls as C

D = C.D
g = gpd.read_file(D + "source_refined.geojson").to_crs(32645)
np.save(D + "src_refined.npy", geometry_mask(g[g.zone == "scar"].geometry, C.SH, C.T40, invert=True))
if not os.path.exists(D + "series_refined.pkl"):
    B.series(D + "src_refined.npy", "_refined")
q = np.load(D + "controls.npz")
# seeded greedy subset with centres at least 1000 m apart, per orbit
def sparse(js):
    P, keep = q["xy"], []
    for j in js:
        if all(np.hypot(*(P[j - 1] - P[k - 1])) >= 1000 for k in keep):
            keep.append(j)
    return keep


rows, joint = [], {}
for name, tag in (("as preregistered", ""), ("refined scar outline", "_refined")):
    out, frac = pd.read_pickle(D + f"series{tag}.pkl")
    for (o, pol), df in out.items():
        js = [j for j in df.columns[1:] if np.isfinite(df[j]).mean() > .9 and frac[o][j] >= .2 * 491]
        for ctl, use in (("all controls", js), ("controls that do not overlap", sparse(js))):
            r = B.residuals(df[[0] + use])
            for w, t0 in (("1 Jul - 25 Aug", "2026-07-01"), ("1 Jun - 25 Aug", "2026-06-01")):
                a = B.anomalies(r, pd.Timestamp(t0), B.FAIL)
                s1 = a.mean().values
                mx = a.abs().max().values
                rows.append(dict(outline=name, controls=ctl, window=w, orbit=o, pol=pol.upper(), n_controls=len(use), n_pass=len(a), src_px=frac[o][0], S1_dB=s1[0], p_S1=B.p_rank(s1)[0],
                                 ctl95=np.nanpercentile(np.abs(s1[1:]), 95), ctl9917=np.nanpercentile(np.abs(s1[1:]), 99.17), largest_pass_dB=mx[0], p_largest_pass=B.p_rank(mx)[0]))
                if name.startswith("as") and ctl == "all controls" and w.startswith("1 Jul"):
                    s = pd.Series(s1, index=[0] + use)
                    joint[(o, pol)] = s / (1.48 * s.iloc[1:].abs().median())
R = pd.DataFrame(rows)
R.to_csv(os.environ.get("RADAR_OUT", "../") + "backscatter_sensitivity.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250, "display.max_columns", 50)
print(R.round(3).to_string())
print("smallest p_S1", R.p_S1.min(), "smallest p of a single pass", R.p_largest_pass.min(), "tests", len(R))
for nm, ks in (("19D and 121D", [k for k in joint if k[0] != "85A"]), ("all six", list(joint))):
    J = pd.concat([joint[k] for k in ks], axis=1).dropna().mean(axis=1)
    print("together", nm, "scaled mean", round(J.iloc[0], 2), "p", B.p_rank(J.values))
