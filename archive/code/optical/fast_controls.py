"""30 control glacier patches moving at a similar speed to the source glacier (20-90 m/yr), for the Sentinel-2 tracking test.

Rule fixed in advance: ITS_LIVE static mosaic speed (median over 3x3 cells) 20-90 m/yr, elevation 4500-5900 m, slope 12-45 deg, landice, 1 km apart;
the 30 closest to the target in standardised (log speed, elevation, slope) distance are kept.
"""
import json

import numpy as np
import rasterio
from common import DATA, ENV
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi

BASE = "https://its-live-data.s3.amazonaws.com/velocity_mosaic/v2/static/cog/ITS_LIVE_velocity_120m_RGI{}_0000_v02_{}.tif"
AREA = (346000, 3113000, 376000, 3143000)
T = from_origin(AREA[0], AREA[3], 120, 120)
sh = (250, 250)
target = (355780, 3130350)


def grab(var):
    out = np.zeros(sh, "f4")
    for reg in ("14A",):
        with rasterio.Env(**ENV), rasterio.open(BASE.format(reg, var)) as d:
            a = np.zeros(sh, "f4")
            reproject(rasterio.band(d, 1), a, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.nearest)
        if (a > 0).mean() > 0.2:
            print(var, "from RGI", reg)
            return a
    return out


v, ice = grab("v"), grab("landice")
v[(v < 0) | (v > 5000)] = np.nan
dem0 = np.load(f"{DATA}/dem_299992_3199927_120.npy")
dem = np.zeros(sh, "f4")
reproject(dem0, dem, src_transform=from_origin(299992, 3199927, 120, 120), src_crs="EPSG:32645", dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.bilinear)
gy, gx = np.gradient(ndi.uniform_filter(dem, 3), 120)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
v3 = ndi.median_filter(np.nan_to_num(v), 3)
i3 = ndi.uniform_filter((ice == 1).astype("f4"), 3)
xs, ys = AREA[0] + 60 + 120 * np.arange(250), AREA[3] - 60 - 120 * np.arange(250)
X, Y = np.meshgrid(xs, ys)
j0, i0 = np.argmin(abs(ys - target[1])), np.argmin(abs(xs - target[0]))
print("target cell: v", v[j0 - 1:j0 + 2, i0 - 1:i0 + 2].round(0), "slope", slope[j0, i0].round(1), "elev", dem[j0, i0].round())
D = np.sqrt((np.log(np.maximum(v3, 1) / 45) / 0.4) ** 2 + ((dem - 5080) / 300) ** 2 + ((slope - slope[j0, i0]) / 8) ** 2)
bad = (v3 < 20) | (v3 > 90) | (dem < 4500) | (dem > 5900) | (slope < 12) | (slope > 45) | (i3 < 0.99) | (np.hypot(X - target[0], Y - target[1]) < 1500)
D[bad] = 99
print("candidate cells", (~bad).sum())
pk = []
while len(pk) < 30:
    j, i = np.unravel_index(np.argmin(D), D.shape)
    if D[j, i] > 50:
        break
    pk.append(dict(id=f"G{len(pk) + 1:02d}", x=float(xs[i]), y=float(ys[j]), v=round(float(v3[j, i]), 1), elev=round(float(dem[j, i])), slope=round(float(slope[j, i]), 1), dist=round(float(D[j, i]), 2)))
    D[np.hypot(X - xs[i], Y - ys[j]) < 1000] = 99
json.dump(pk, open(f"{DATA}/fast_controls.json", "w"), indent=1)
for p in pk:
    print(p)
