"""Add post-failure bursts to bursts.json, submit the three pairs that span the failure (to map its footprint),
and fetch the annotation XML of one 2026 burst per track (orbit + timing for the geometry)."""
import json
import pathlib
import re

from edl import fetch, get

D = pathlib.Path("./data/s1slc")
fs = json.load(open(D / "bursts.json"))
have = {f["properties"]["sceneName"] for f in fs}
r = get("https://api.daac.asf.alaska.edu/services/search/param",
        params={"dataset": "SLC-BURST", "intersectsWith": "POINT(85.5251 28.2884)", "output": "geojson", "polarization": "VV",
                "maxResults": 100, "start": "2026-08-26T00:00:00Z", "end": "2026-09-30T00:00:00Z"}, timeout=120)
new = [f for f in r.json()["features"] if f["properties"]["sceneName"] not in have]
fs += new
json.dump(fs, open(D / "bursts.json", "w"))
print("added", len(new), "bursts; total", len(fs))

for want in ("20260824", "20260819", "20260816"):
    p = next(f["properties"] for f in fs if f["properties"]["startTime"][:10].replace("-", "") == want)
    x = fetch(p["additionalUrls"][0], D / f"burst_{p['pathNumber']:03d}_{want}.xml")
    t = x.read_text(encoding="utf8", errors="replace")
    print(x.name, len(t), "orbit vectors", len(re.findall("<orbit>", t)), "bursts", len(re.findall("<burst>", t)))
dem = "./data/radar/dem30.tif"
import rasterio  # noqa: E402

with rasterio.open(dem) as s:
    print(s.crs, s.bounds, s.res, s.shape)
