"""Which acquisitions show the face? Combine the SCL cloud mask over the scar with a texture match to a clear reference. Writes visible.json."""
import glob
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import DATA, FACE, TO_UTM, grid
from rasterio.features import rasterize
from scipy import ndimage as ndi
from shapely.geometry import shape
from shapely.ops import transform

scar = next(f for f in json.load(open(f"{DATA}/source_refined.geojson"))["features"] if f["properties"]["zone"] == "scar")
scar = transform(TO_UTM.transform, shape(scar["geometry"]))
m10 = rasterize([scar], grid(FACE, 10)[1], transform=grid(FACE, 10)[0]).astype(bool)
m20 = rasterize([scar], grid(FACE, 20)[1], transform=grid(FACE, 20)[0]).astype(bool)
Z = [np.load(f) for f in sorted(glob.glob(f"{DATA}/face_*.npz"))]
ids, t, orb, tile = (np.concatenate([z[k] for z in Z]) for k in ("id", "t", "orbit", "cloud"))
nir = np.concatenate([z["nir"] for z in Z])
scl = np.concatenate([z["scl"] for z in Z])
nodata = (nir[:, m10] == 0).mean(1) > 0.05
cl = np.isin(scl[:, m20], (8, 9, 10)).mean(1)


def hp(a):
    a = np.log(a.astype("f4") + 200)
    return ndi.gaussian_filter(a, 1) - ndi.gaussian_filter(a, 6)


H = np.stack([hp(a)[m10] for a in nir])
H = (H - H.mean(1, keepdims=True)) / (H.std(1, keepdims=True) + 1e-6)
month = np.array([int(s[5:7]) for s in t])
year = np.array([int(s[:4]) for s in t])
post = np.array([s[:10] >= "2026-08-26" for s in t])
day = np.array([np.datetime64(s[:10]).astype(int) for s in t])
ncc = np.full(len(t), np.nan)
clear = (cl < 0.02) & ~nodata
for i in range(len(t)):
    if nodata[i]:
        continue
    # reference: clear scenes on the same orbit, same side of the event, nearest in day-of-year then in time
    c = np.where(clear & (orb == orb[i]) & (post == post[i]) & (abs(day - day[i]) > 0))[0]
    dy = abs(day[c] - day[i])
    doy = np.minimum(dy % 365, 365 - dy % 365)
    c = c[np.argsort(doy + dy / 365 * 10)[:9]]
    if len(c):
        ncc[i] = np.sort(H[c] @ H[i] / H.shape[1])[-3:].mean()
rows = [dict(id=str(ids[i]), t=str(t[i]), orbit=int(orb[i]), tile_cloud=float(tile[i]), scl_cloud=round(float(cl[i]), 3), ncc=None if np.isnan(ncc[i]) else round(float(ncc[i]), 3),
             nodata=bool(nodata[i])) for i in range(len(t))]
json.dump(rows, open(f"{DATA}/visible.json", "w"))
summer = np.isin(month, (6, 7, 8, 9)) & ~nodata
print("scenes", len(t), "nodata", nodata.sum(), "summer", summer.sum())
print("NCC percentiles for summer scenes with SCL cloud <2%:", np.nanpercentile(ncc[summer & clear], [5, 25, 50, 75, 95]).round(2))
print("NCC percentiles for summer scenes with SCL cloud >90%:", np.nanpercentile(ncc[summer & (cl > .9)], [5, 25, 50, 75, 95]).round(2))
# montage: evenly spaced through NCC, to set the visibility threshold by eye
o = np.where(summer & (year >= 2019) & np.isfinite(ncc))[0]
o = o[np.argsort(ncc[o])]
o = o[np.linspace(0, len(o) - 1, 48).astype(int)]
fig, ax = plt.subplots(6, 8, figsize=(22, 13))
for a, i in zip(ax.flat, o):
    im = nir[i][50:215, 200:360].astype("f4")
    lo, hi = np.percentile(im, [2, 98])
    a.imshow(np.clip((im - lo) / (hi - lo + 1), 0, 1), cmap="gray")
    a.contour(m10[50:215, 200:360], [0.5], colors="r", linewidths=0.6)
    a.set_title(f"{t[i][:10]} ncc {ncc[i]:.2f} scl {cl[i] * 100:.0f}%", fontsize=9)
    a.axis("off")
plt.tight_layout()
plt.savefig(f"{DATA}/visible_montage.png", dpi=60)
