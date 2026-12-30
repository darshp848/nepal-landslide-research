"""Landsat Collection 2 L2 chips of the face, 1987-2026, May-December, from Planetary Computer (anonymous signing). Saves landsat_face.npz."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import planetary_computer as pc
import rasterio
import requests
from common import DATA, ENV, FACE, grid
from rasterio.warp import Resampling, reproject

API = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
T, sh = grid(FACE, 30)
B = ("blue", "green", "red", "nir08", "swir16", "qa_pixel")


def search(y):
    body = {"collections": ["landsat-c2-l2"], "datetime": f"{y}-05-01T00:00:00Z/{y}-12-20T00:00:00Z", "limit": 200,
            "intersects": {"type": "Point", "coordinates": [85.5251, 28.2884]}, "query": {"eo:cloud_cover": {"lt": 70}}}
    for _ in range(3):
        r = requests.post(API, json=body, timeout=60)
        if r.ok:
            return r.json()["features"]
    print("search failed", y, r.status_code)
    return []


def chip(f):
    try:
        out = []
        for b in B:
            a = f["assets"].get(b)
            if a is None:
                return None
            with rasterio.Env(**{**ENV, "AWS_NO_SIGN_REQUEST": "NO"}), rasterio.open(pc.sign_url(a["href"])) as d:
                o = np.zeros(sh, "u2")
                reproject(rasterio.band(d, 1), o, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.nearest)
                out.append(o)
        return np.stack(out)
    except Exception as e:
        print("fail", f["id"], str(e)[:80])
        return None


with ThreadPoolExecutor(6) as ex:
    F = [f for q in ex.map(search, range(1987, 2027)) for f in q]
F = [f for f in F if not (f["properties"].get("platform") == "landsat-7" and f["properties"]["datetime"] > "2003-06")]
print(len(F), "scenes")
with ThreadPoolExecutor(12) as ex:
    C = list(ex.map(chip, F))
ok = [k for k, c in enumerate(C) if c is not None and (c[2] > 0).mean() > 0.95]
np.savez_compressed(f"{DATA}/landsat_face.npz", id=[F[k]["id"] for k in ok], t=[F[k]["properties"]["datetime"] for k in ok],
                    plat=[F[k]["properties"]["platform"] for k in ok], cloud=[F[k]["properties"]["eo:cloud_cover"] for k in ok], chips=np.stack([C[k] for k in ok]))
print(len(ok), "saved")
