"""Tidy aspect tables from the visibility classes; also restricted to ground inside at least one ascending and one descending swath of each mission."""
import json
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask

D = os.environ.get("RADAR_DATA", "./data/")
OUT = os.environ.get("RADAR_OUT", "../")
with rasterio.open(D + "visibility_class.tif") as s:
    code, names, T = s.read(), list(s.descriptions), s.transform
t = np.load(D + "terrain_box.npz")
slope, asp, z = t["slope"], t["aspect"], t["z"]
dom = (slope > 30) & (z > 4000)
ix = {n: i for i, n in enumerate(names)}
S1 = ["S1_85A", "S1_12A", "S1_19D", "S1_121D"]
NI = [n for n in names if n.startswith("NI")]
sets = {"Sentinel-1": S1, "NISAR": NI, "Sentinel-1 + NISAR": S1 + NI}
inn = lambda l: (code[[ix[n] for n in l]] > 0).any(0)
full = inn(["S1_85A", "S1_12A"]) & inn(["S1_19D", "S1_121D"]) & inn([n for n in NI if n.endswith("A")]) & inn([n for n in NI if n.endswith("D")])
g1 = gpd.read_file(D + "source.geojson").to_crs(32645)
g2 = gpd.read_file(D + "source_refined.geojson").to_crs(32645)
src = {"failed slope (first pass outline)": geometry_mask(g1.geometry, dom.shape, T, invert=True), "failed slope (refined scar)": geometry_mask(g2[g2.zone == "scar"].geometry, dom.shape, T, invert=True)}
oct_ = np.floor(((asp + 22.5) % 360) / 45).astype(int)
A = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
regs = {"all aspects": dom, **{a: dom & (oct_ == i) for i, a in enumerate(A)}}
rows = []
cnt = {(k, lev): (code[[ix[n] for n in l]] >= lev).sum(0) for k, l in sets.items() for lev in (3, 4, 5)}
for area, extra in (("200 x 100 km box", np.ones_like(dom)), ("inside both look directions of both missions", full)):
    rr = {k: v & extra for k, v in regs.items()}
    if area.startswith("200"):
        rr.update(src)
    for rn, m in rr.items():
        for (k, lev), n in cnt.items():
            q = n[m]
            rows.append(dict(area=area, region=rn, km2=m.sum() * 9e-4, satellites=k, test={3: "imaged", 4: "well seen (sensitivity >= 0.3)", 5: "well seen (sensitivity >= 0.5)"}[lev],
                             pct_0=100 * (q == 0).mean(), pct_1=100 * (q == 1).mean(), pct_2plus=100 * (q >= 2).mean()))
R = pd.DataFrame(rows)
R.to_csv(OUT + "visibility_by_aspect.csv", index=False, float_format="%.1f")
tr = []
for n in names:
    c = code[ix[n]]
    for rn, m in {**regs, **src}.items():
        q = c[m]
        q = q[q > 0]
        if len(q) > 50:
            tr.append(dict(track=n, region=rn, pct_in_swath=100 * len(q) / m.sum(), shadow=100 * (q == 1).mean(), layover=100 * (q == 2).mean(), imaged_but_poor=100 * (q == 3).mean(), well_seen_03=100 * (q >= 4).mean(), well_seen_05=100 * (q == 5).mean()))
pd.DataFrame(tr).to_csv(OUT + "visibility_by_track.csv", index=False, float_format="%.1f")
print("domain km2", dom.sum() * 9e-4, "fully covered", (dom & full).sum() / dom.sum())
P = R[R.test != "imaged"].pivot_table(index=["area", "region"], columns=["test", "satellites"], values="pct_0", sort=False)
pd.set_option("display.width", 250, "display.max_columns", 50)
print(P.round(1).to_string())
print(R[R.region.str.startswith("failed")].round(1).to_string())
q = pd.DataFrame(tr)
print(q[q.region.str.startswith("failed")].round(1).to_string())
