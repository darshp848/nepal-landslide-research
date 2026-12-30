"""Shared helpers for the optical track: scene catalogue, windowed band reads, grid and DEM."""
import json
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
import requests
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

ROOT = "."
DATA = f"{ROOT}/data/optical"
FIG = f"{ROOT}/figures"
os.makedirs(DATA, exist_ok=True)
API = "https://earth-search.aws.element84.com/v1/search"
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_TIMEOUT="40",
           GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="1", VSI_CACHE="FALSE", GDAL_CACHEMAX=256)
FACE = (352600, 3128600, 356800, 3131400)   # small window on the face and upper valley
WIDE = (347000, 3123000, 363000, 3136000)   # window used for tracking and controls
TO_UTM = Transformer.from_crs(4326, 32645, always_xy=True)


def catalogue(refresh=False):
    """Every Sentinel-2 L2A scene on tile 45RUM, one row per acquisition, oldest first."""
    path = f"{DATA}/s2_catalogue.json"
    if os.path.exists(path) and not refresh:
        return json.load(open(path))

    def year(y):
        body = {"collections": ["sentinel-2-l2a"], "datetime": f"{y}-01-01T00:00:00Z/{y}-12-31T23:59:59Z", "limit": 100,
                "query": {"grid:code": {"eq": "MGRS-45RUM"}},
                "sortby": [{"field": "properties.datetime", "direction": "asc"}]}
        out, url = [], API
        while True:
            r = requests.post(url, json=body, timeout=60)
            r.raise_for_status()
            j = r.json()
            out += j["features"]
            nxt = [k for k in j.get("links", []) if k["rel"] == "next"]
            if not nxt or not j["features"]:
                return out
            body = nxt[0].get("body", body)

    with ThreadPoolExecutor(6) as ex:
        feats = [f for ys in ex.map(year, range(2015, 2027)) for f in ys]
    rows = []
    for f in feats:
        p = f["properties"]
        rows.append(dict(id=f["id"], t=p["datetime"], cloud=p.get("eo:cloud_cover"), plat=p.get("platform"),
                         baseline=p.get("s2:processing_baseline"), off=p.get("earthsearch:boa_offset_applied"),
                         sunaz=p.get("view:sun_azimuth"), sunel=p.get("view:sun_elevation"),
                         product=p.get("s2:product_uri"), nodata=p.get("s2:nodata_pixel_percentage"),
                         href={b: f["assets"][b]["href"] for b in ("red", "green", "blue", "nir", "swir16", "scl")}))
    rows.sort(key=lambda r: r["t"])
    json.dump(rows, open(path, "w"))
    return rows


def orbit(row):
    """Relative orbit number from the product name (Rxxx), or None."""
    u = row["product"] or ""
    i = u.find("_R")
    return int(u[i + 2:i + 5]) if i > 0 else None


def grid(b, res=10):
    return from_origin(b[0], b[3], res, res), (int((b[3] - b[1]) / res), int((b[2] - b[0]) / res))


def read(href, b, res=10, resampling=Resampling.nearest):
    """Read one band on bounds b at res metres. Returns float32 or None on failure."""
    try:
        with rasterio.Env(**ENV), rasterio.open(href) as d:
            return d.read(1, window=from_bounds(*b, d.transform), out_shape=grid(b, res)[1], boundless=True,
                          fill_value=0, resampling=resampling).astype("f4")
    except Exception as e:
        print("read fail", href[-60:], str(e)[:80])
        return None


def dem_on(b, res=10):
    path = f"{DATA}/dem_{b[0]}_{b[3]}_{res}.npy"
    if os.path.exists(path):
        return np.load(path)
    T, sh = grid(b, res)
    out = np.zeros(sh, "f4")
    name = "Copernicus_DSM_COG_10_N28_00_E085_00_DEM"
    with rasterio.Env(**ENV), rasterio.open(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif") as d:
        reproject(rasterio.band(d, 1), out, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.bilinear)
    np.save(path, out)
    return out


def rgb(r, g, b, top=6000, gamma=0.6):
    return np.clip(np.dstack([r, g, b]) / top, 0, 1) ** gamma
