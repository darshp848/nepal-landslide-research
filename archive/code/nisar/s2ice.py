"""Is the coherent patch rock or ice? Three pre-event Sentinel-2 scenes, small window, NDSI > 0.4 = snow or ice."""
import json
import os
import sys

import geopandas as gpd
import matplotlib
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = "."
sys.path.insert(0, f"{ROOT}/code")
from netcap import net_slot  # noqa: E402

ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_TIMEOUT="40", GDAL_HTTP_MAX_RETRY="3", GDAL_NUM_THREADS="2")
B = (353400, 3128000, 357400, 3132000)
IDS = ["S2C_45RUM_20260812_0_L2A", "S2B_45RUM_20260615_0_L2A", "S2C_45RUM_20251013_0_L2A"]
rows = {r["id"]: r for r in json.load(open(f"{ROOT}/data/optical/s2_catalogue.json"))}
fn = f"{ROOT}/data/nisar/s2_ice.npz"
if not os.path.exists(fn):
    d = {}
    for i in IDS:
        for b in ("red", "green", "blue", "nir", "swir16", "scl"):
            with net_slot(), rasterio.Env(**ENV), rasterio.open(rows[i]["href"][b]) as s:
                d[f"{i[10:18]}_{b}"] = s.read(1, window=from_bounds(*B, s.transform), out_shape=(400, 400)).astype("f4")
    with open(fn + ".part", "wb") as f:
        np.savez_compressed(f, **d)
    os.replace(fn + ".part", fn)
z = np.load(fn)
tr = from_origin(B[0], B[3], 10, 10)
g = gpd.read_file(f"{ROOT}/data/optical/source_refined.geojson").to_crs(32645)
scar = ~geometry_mask(g[g.zone == "scar"].geometry, (400, 400), tr)
rgi = gpd.read_file(f"{ROOT}/data/nisar/rgi7_clip.geojson")
m = np.load(f"{ROOT}/data/nisar/patch_mask.npz")
X, Y = np.meshgrid(B[0] + 5 + 10 * np.arange(400), B[3] - 5 - 10 * np.arange(400))
ci, ri = np.round((X - m["x"][0]) / 5).astype(int), np.round((m["y"][0] - Y) / 5).astype(int)
patch = m["patch"][np.clip(ri, 0, 1199), np.clip(ci, 0, 1199)]
fig, ax = plt.subplots(1, 3, figsize=(18, 6.4))
for a, d in zip(ax, ("20260812", "20260615", "20251013")):
    gr, sw, nr, rd, sc = (z[f"{d}_{b}"] for b in ("green", "swir16", "nir", "red", "scl"))
    nd = (gr - sw) / (gr + sw + 1)
    cloud = np.isin(sc, (3, 8, 9, 10))
    ice = nd > 0.4
    for nm, q in (("patch", patch), ("scar", scar)):
        k = q & ~cloud
        print(f"{d} {nm}: cloud or shadow class {cloud[q].mean():.2f}; snow/ice share of clear cells {ice[k].mean() if k.any() else np.nan:.2f}; "
              f"median NDSI {np.median(nd[k]) if k.any() else np.nan:.2f}, NDVI {np.median(((nr - rd) / (nr + rd + 1))[k]) if k.any() else np.nan:.2f}, "
              f"green reflectance {np.median(gr[k]) if k.any() else np.nan:.0f}; all cells share {ice[q].mean():.2f}")
    rgb = np.stack([rd, gr, z[f"{d}_blue"]], -1)
    a.imshow(np.clip(rgb / np.percentile(rgb[~cloud], 97) if (~cloud).any() else rgb / 5000, 0, 1) ** 0.7, extent=[B[0], B[2], B[1], B[3]])
    g[g.zone == "scar"].boundary.plot(ax=a, color="lime", lw=1.3)
    rgi.boundary.plot(ax=a, color="deepskyblue", lw=0.7)
    a.contour(X, Y, patch, [0.5], colors="red", linewidths=1.2)
    a.contour(X, Y, ice, [0.5], colors="w", linewidths=0.4)
    a.set_xlim(354500, 356700)
    a.set_ylim(3129000, 3131200)
    a.set_title(f"Sentinel-2 {d[:4]}-{d[4:6]}-{d[6:]}", fontsize=10)
    a.tick_params(labelsize=7)
fig.text(0.01, 0.01, "Contains modified Copernicus Sentinel data 2025-2026. Green: scar. Red: coherent NISAR patch. Blue: RGI 7.0. White: NDSI 0.4.", fontsize=8)
plt.tight_layout(rect=(0, 0.03, 1, 1))
plt.savefig(f"{ROOT}/data/nisar/s2_ice.png", dpi=75)
