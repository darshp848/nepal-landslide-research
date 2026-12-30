"""RGI 7.0 region 15 outlines (OGGM mirror, open), clipped to the 40 km window. One download under net_slot."""
import io
import os
import sys
import time

import geopandas as gpd
import requests

ROOT = "."
sys.path.insert(0, f"{ROOT}/code")
from netcap import net_slot  # noqa: E402

out = f"{ROOT}/data/nisar/rgi7_clip.geojson"
if not os.path.exists(out):
    t = time.time()
    u = "https://cluster.klima.uni-bremen.de/~fmaussion/misc/rgi7_data/l5_rgi7b1_zip/RGI2000-v7.0-G-15_south_asia_east.zip"
    with net_slot():
        r = requests.get(u, timeout=90)
    r.raise_for_status()
    z = f"{ROOT}/data/nisar/_rgi.zip"
    open(z, "wb").write(r.content)
    print(len(r.content) / 1e6, "MB", time.time() - t, "s")
    g = gpd.read_file(f"zip://{z}", bbox=(85.2, 28.0, 85.85, 28.6))
    g.to_crs(32645).to_file(out + ".part", driver="GeoJSON")
    os.replace(out + ".part", out)
    os.remove(z)
g = gpd.read_file(out)
print(len(g), "glaciers", g.crs, round(g.area.sum() / 1e6, 1), "km2; source date", g.src_date.min(), g.src_date.max())
