"""For how much of the year is usual 12-day coherence high enough to lose? Open Global Seasonal Sentinel-1 coherence (Dec 2019 to Nov 2020, 3 arc seconds,
median per season; Kellndorfer and others 2022, 10.1038/s41597-022-01189-6). Windows only. Different look number from HyP3, so the numbers are a guide.
Writes coh/blind.csv: per case and season the median over the scar and over slopes steeper than 25 deg within 10 km."""
import csv
import json
import math
import sys
import time

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import shape

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

C = "./data/s1slc/coh"
BASE = "https://sentinel-1-global-coherence-earthbigdata.s3.us-west-2.amazonaws.com/data/tiles"
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="40", GDAL_HTTP_MAX_RETRY="2")
SEASONS = ("winter", "spring", "summer", "fall")


def tile(la, lo):
    return f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"


def window(lat, lon, half, season):
    dx = half / 111320 / math.cos(math.radians(lat))
    dy = half / 111320
    for la in (math.floor(lat) + 1, math.floor(lat)):  # tiles are named by the upper left corner; checked against the file's own bounds
        t = tile(la, math.floor(lon))
        for pol in ("vv", "hh"):
            try:
                with net_slot(), rasterio.Env(**ENV), rasterio.open(f"{BASE}/{t}/{t}_{season}_{pol}_COH12.tif") as s:
                    b = s.bounds
                    if not (b.left <= lon <= b.right and b.bottom <= lat <= b.top):
                        break
                    w = from_bounds(max(b.left, lon - dx), max(b.bottom, lat - dy), min(b.right, lon + dx), min(b.top, lat + dy), s.transform).round_offsets().round_lengths()
                    return s.read(1, window=w).astype("f4"), s.window_transform(w), pol, t
            except rasterio.errors.RasterioIOError as e:
                msg = str(e)[:90]
    return None, None, msg, t


if __name__ == "__main__":
    t0 = time.monotonic()
    cases = json.load(open(f"{C}/cases.json"))
    try:
        done = json.load(open(f"{C}/blind.json"))
    except FileNotFoundError:
        done = {}
    sites = {k: (shape(v["geometry"]).centroid.y, shape(v["geometry"]).centroid.x, shape(v["geometry"])) for k, v in cases.items()}
    sites["langtang_2026"] = (28.288, 85.527, None)
    for k, (la, lo, g) in sites.items():
        o = done.setdefault(k, {})
        for s in SEASONS:
            if s in o:
                continue
            if time.monotonic() - t0 > 100:
                break
            a, tr, pol, t = window(la, lo, 10000, s)
            if a is None:
                o[s] = dict(scar=None, note=pol, tile=t)
                continue
            if g is None:
                r, c = [int(x) for x in rasterio.transform.rowcol(tr, lo, la)]
                m = np.zeros(a.shape, bool)
                m[max(r - 3, 0):r + 4, max(c - 3, 0):c + 4] = True
            else:
                m = ~geometry_mask([g], a.shape, tr, all_touched=True)
            v = a[m & (a > 0)]
            o[s] = dict(scar=round(float(np.median(v)) / 100, 2) if len(v) else None, n=int(len(v)), scene=round(float(np.median(a[a > 0])) / 100, 2) if (a > 0).any() else None,
                        scene_45=round(float((a[a > 0] >= 45).mean()), 2) if (a > 0).any() else None, scene_71=round(float((a[a > 0] >= 71).mean()), 2) if (a > 0).any() else None, pol=pol, tile=t)
        json.dump(done, open(f"{C}/blind.json", "w"), indent=0)
        print(k, {s: (o[s].get("scar"), o[s].get("scene"), o[s].get("scene_45"), o[s].get("note")) for s in o}, flush=True)
    with open(f"{C}/blind.csv", "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["case", "season", "scar", "scene", "scene_share_045", "scene_share_071", "pol", "tile"])
        for k, o in done.items():
            for s, v in o.items():
                w.writerow([k, s, v.get("scar"), v.get("scene"), v.get("scene_45"), v.get("scene_71"), v.get("pol"), v.get("tile")])
