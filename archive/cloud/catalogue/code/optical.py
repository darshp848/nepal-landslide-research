"""Optical check of 20 random "moving" units. Usage: python optical.py [catalogue folder]
Fixed before any image was opened:
 - sample: numpy default_rng(20261224), 20 of the moving units in ID order, without replacement;
 - images: Sentinel-2 L2A bands 4, 3, 2 (changed before labelling: the ready-made true-colour picture is saturated on snow), 10 m, 1 Oct to 20 Dec 2026, the scene with the least cloud and snow-cloud confusion over the chip;
 - labels: glacier (crevasses, flow bands or a smooth tongue or ice apron over most of the flagged area), debris (loose or debris-covered
   ground, moraine, rock glacier), rock_slope (bare rock wall or ridge), nothing_clear (shadow, cloud, fresh snow, or no feature to name);
 - the glacier inventory is not shown on the sheet, so it cannot steer the reading. It is compared afterwards."""
import json
import os
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

F = sys.argv[1] if len(sys.argv) > 1 else "../"
K = os.environ.get("CAT_DATA", "./data/")
HALF = 1300.0
u = pd.read_csv(F + "units.csv", low_memory=False)
mv = np.sort(u.unit_id[u.status == "moving"].to_numpy(str))
pick = np.sort(np.random.default_rng(20261224).choice(mv, 20, replace=False))
G = gpd.read_file(F + "slope_catalogue.gpkg", layer="units").set_index("unit_id")
o = pd.read_csv(F + "observations.csv", low_memory=False)
z = gpd.read_file(K + "meena/inventory/candidates_attributed.gpkg").to_crs(32645)
cl = pd.read_csv(os.environ.get("CAT_PACKET", "./work/packet_cat/") + "insar_flagged_clusters.csv")
meta, chips = [], []
for i in pick:
    g = G.geometry[i]
    m = o[(o.unit_id == i) & (o.result == "motion")]
    c = g.representative_point()
    zz = z[z.intersects(g)]
    if len(zz):
        c = zz.geometry.intersection(g).union_all().representative_point()
    else:
        r = [int(s.split("-")[1]) for s in m.source_ref if s.startswith("cluster-")]
        if r:
            q = cl[(cl["rank"] == r[0]) & (cl["sign"] != "reversed")].iloc[0]
            c = gpd.GeoSeries.from_xy([q.lon], [q.lat], crs=4326).to_crs(32645).iloc[0]
    ll = gpd.GeoSeries([c], crs=32645).to_crs(4326).iloc[0]
    it = requests.post("https://earth-search.aws.element84.com/v1/search", json=dict(collections=["sentinel-2-l2a"], intersects=dict(type="Point", coordinates=[ll.x, ll.y]), datetime="2026-10-01T00:00:00Z/2026-12-20T23:59:59Z", limit=60, query={"eo:cloud_cover": {"lt": 40}}), timeout=60).json()["features"]
    best = None
    for f in sorted(it, key=lambda f: f["properties"]["eo:cloud_cover"])[:8]:
        a = f["assets"]
        try:
            with rasterio.open(a["scl"]["href"]) as s:
                if s.crs.to_epsg() != 32645:
                    continue
                v = s.read(1, window=from_bounds(c.x - HALF, c.y - HALF, c.x + HALF, c.y + HALF, s.transform), boundless=True, fill_value=0)
            bad = np.isin(v, (0, 1, 3, 8, 9, 10)).mean()
        except Exception as e:
            print("skip", f["id"], type(e).__name__)
            continue
        if best is None or bad < best[0] - .02:
            best = (bad, f)
    if best is None:
        meta.append(dict(unit_id=i, scene="none"))
        chips.append(np.zeros((260, 260, 3), "uint16"))
        continue
    f = best[1]
    v = []
    for band in ("red", "green", "blue"):
        with rasterio.open(f["assets"][band]["href"]) as s:
            v.append(s.read(1, window=from_bounds(c.x - HALF, c.y - HALF, c.x + HALF, c.y + HALF, s.transform), boundless=True, fill_value=0, out_shape=(260, 260), resampling=Resampling.nearest))
    chips.append(np.stack(v, 2))
    meta.append(dict(unit_id=i, scene=f["id"], date=f["properties"]["datetime"][:10], bad_share=round(float(best[0]), 2), x=c.x, y=c.y, source=" + ".join(sorted(set(m.source_id))), n_zones=len(zz)))
    print(meta[-1], flush=True)
pd.DataFrame(meta).to_csv(K + "optical_meta.csv", index=False)
np.savez_compressed(K + "optical_chips.npz", chips=np.array(chips))
