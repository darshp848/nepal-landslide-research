"""Before/after Sentinel-2 chips over Langtang Lirung, to pin down the collapse source."""
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
import requests
from pyproj import Transformer
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

ROOT = "."
W, S_, E, N = 85.44, 28.23, 85.60, 28.34
API = "https://earth-search.aws.element84.com/v1/search"
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_TIMEOUT="40")

to_utm = Transformer.from_crs(4326, 32645, always_xy=True)
x0, y0 = to_utm.transform(W, S_)
x1, y1 = to_utm.transform(E, N)
bounds = [round(v / 20) * 20 for v in (x0, y0, x1, y1)]


def best(dt):
    r = requests.post(API, json={"collections": ["sentinel-2-l2a"], "datetime": dt, "limit": 100,
                                 "intersects": {"type": "Point", "coordinates": [85.517, 28.28]},
                                 "query": {"eo:cloud_cover": {"lt": 10}}}, timeout=40).json()["features"]
    return sorted(r, key=lambda f: f["properties"]["eo:cloud_cover"])[0]


def read(args):
    item, band = args
    with rasterio.Env(**ENV), rasterio.open(item["assets"][band]["href"]) as d:
        w = from_bounds(*bounds, d.transform)
        shape = (int((bounds[3] - bounds[1]) / 10), int((bounds[2] - bounds[0]) / 10))
        return d.read(1, window=w, out_shape=shape, boundless=True).astype("f4")


pre = best("2025-10-10T00:00:00Z/2025-11-20T00:00:00Z")
post = best("2026-10-15T00:00:00Z/2026-11-20T00:00:00Z")
print("pre", pre["id"], "post", post["id"])
bands = ["red", "green", "blue", "nir", "swir16"]
with ThreadPoolExecutor(10) as ex:
    arr = list(ex.map(read, [(i, b) for i in (pre, post) for b in bands]))
P, Q = np.stack(arr[:5]), np.stack(arr[5:])

T = rasterio.transform.from_origin(bounds[0], bounds[3], 10, 10)
dem = np.zeros(P.shape[1:], "f4")
name = "Copernicus_DSM_COG_10_N28_00_E085_00_DEM"
with rasterio.Env(**ENV), rasterio.open(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif") as d:
    reproject(rasterio.band(d, 1), dem, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.bilinear)

np.savez_compressed(f"{ROOT}/data/s2_prepost.npz", pre=P, post=Q, dem=dem, bounds=bounds)
rgb = lambda A: np.clip(np.moveaxis(A[:3], 0, -1) / 9000, 0, 1) ** 0.6
ndsi = lambda A: (A[1] - A[4]) / (A[1] + A[4] + 1)
fig, ax = plt.subplots(1, 3, figsize=(27, 11))
ext = [bounds[0] / 1000, bounds[2] / 1000, bounds[1] / 1000, bounds[3] / 1000]
gx = np.linspace(ext[0], ext[1], dem.shape[1])
gy = np.linspace(ext[3], ext[2], dem.shape[0])
for a, img, t in ((ax[0], rgb(P), pre["id"]), (ax[1], rgb(Q), post["id"])):
    a.imshow(img, extent=ext)
    a.set_title(t)
ax[2].imshow(ndsi(Q) - ndsi(P), extent=ext, cmap="RdBu", vmin=-1, vmax=1)
ax[2].set_title("NDSI change (red = snow/ice lost)")
for a in ax:
    c = a.contour(gx, gy, dem, levels=np.arange(3000, 7300, 400), colors="yellow" if a is not ax[2] else "k", linewidths=0.5)
    a.clabel(c, fontsize=7)
    a.set_xticks(np.arange(np.ceil(ext[0]), ext[1], 1))
    a.set_yticks(np.arange(np.ceil(ext[2]), ext[3], 1))
    a.grid(alpha=0.25)
plt.tight_layout()
plt.savefig(f"{ROOT}/figures/s2_locate.png", dpi=75)
