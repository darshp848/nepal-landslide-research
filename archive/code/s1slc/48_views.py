"""Place two published figures that have no coordinate grid (Karrat, Dickson) by matching their coastline to the GLO-30 coastline, and draw hillshades for checking.
No radar data are used."""
import sys

import matplotlib
import numpy as np
import rasterio
from pyproj import Transformer
from scipy import ndimage as ndi

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
C = "./data/s1slc/coh"


def dem(k):
    with rasterio.open(f"{C}/dem/{k}.tif") as d:
        return d.read(1), d.transform, d.crs.to_epsg()


def shade(z):
    gy, gx = np.gradient(z, 20.0)
    s = np.arctan(np.hypot(gx, gy))
    a = np.arctan2(-gx, gy)
    return np.cos(np.radians(45)) * np.cos(s) + np.sin(np.radians(45)) * np.sin(s) * np.cos(np.radians(315) - a)


def fit(k, pts, anchor, where, reach=1500):
    """pts: coastline points (east, north) in m relative to the anchor of the figure; where: published lon, lat of the anchor."""
    z, tr, e = dem(k)
    sea = ndi.binary_opening(z <= 1.0, iterations=2)
    lab, n = ndi.label(sea)
    sea = lab == 1 + np.argmax(ndi.sum(sea, lab, range(1, n + 1)))
    d = np.where(sea, ndi.distance_transform_edt(sea), ndi.distance_transform_edt(~sea)) * 20.0
    x0, y0 = Transformer.from_crs(4326, e, always_xy=True).transform(*where)
    best = []
    for dx in range(-reach, reach + 1, 20):
        for dy in range(-reach, reach + 1, 20):
            c = (x0 + dx + pts[:, 0] - tr.c) / 20.0
            r = (tr.f - y0 - dy - pts[:, 1]) / 20.0
            v = ndi.map_coordinates(d, [r - .5, c - .5], order=1, cval=2000.0)
            best.append((float(np.sqrt(np.mean(np.minimum(v, 400) ** 2))), dx, dy))
    best.sort()
    print(k, "published anchor", round(x0), round(y0), "best shift east, north and misfit (m):", [(b[1], b[2], round(b[0])) for b in best[:4]],
          "| range of shifts within 20 m of the best:", [(min(b[i] for b in best if b[0] < best[0][0] + 20), max(b[i] for b in best if b[0] < best[0][0] + 20)) for i in (1, 2)])
    return x0 + best[0][1], y0 + best[0][2]


karrat = np.array([(630, 1020), (700, 1018), (760, 1018), (810, 1018), (870, 1022), (920, 1045), (960, 1060), (1000, 1088), (1060, 1106), (1130, 1128)], float)
karrat = np.c_[(karrat[:, 0] - 1125) / 80.5 * 1000, (980 - karrat[:, 1]) / 80.5 * 1000]
dick = np.array([(195, 455), (250, 437), (330, 400), (400, 365), (500, 335)], float)
dick = np.c_[(dick[:, 0] - 425) / 198 * 1000, (630 - dick[:, 1]) / 198 * 1000]
P = {}
P["karrat"] = fit("karrat", karrat, None, (-52.33667, 71.64333))
P["dickson"] = fit("dickson", dick, None, (-26.95, 72.81))
f, ax = plt.subplots(1, 3, figsize=(21, 7.4))
for a, k in zip(ax, ("karrat", "dickson", "tracyarm")):
    z, tr, e = dem(k)
    ex = (tr.c / 1e3, tr.c / 1e3 + z.shape[1] * .02, tr.f / 1e3 - z.shape[0] * .02, tr.f / 1e3)
    a.imshow(shade(z), extent=ex, cmap="gray")
    x = np.linspace(ex[0], ex[1], z.shape[1])
    y = np.linspace(ex[3], ex[2], z.shape[0])
    a.contour(x, y, z, levels=[1], colors="deepskyblue", linewidths=1.2)
    a.contour(x, y, z, levels=np.arange(200, 3000, 200), colors="orange", linewidths=.4)
    if k in P:
        q = karrat if k == "karrat" else dick
        a.plot((P[k][0] + q[:, 0]) / 1e3, (P[k][1] + q[:, 1]) / 1e3, "r.-", lw=.8)
        a.plot(P[k][0] / 1e3, P[k][1] / 1e3, "r*")
        a.set_xlim(P[k][0] / 1e3 - 4, P[k][0] / 1e3 + 3)
        a.set_ylim(P[k][1] / 1e3 - 3, P[k][1] / 1e3 + 3)
    a.set_title(f"{k} EPSG {e}")
    a.grid(alpha=.3)
f.tight_layout()
f.savefig(f"{C}/pages/views.png", dpi=80)
if "tracy" in sys.argv:
    im = Image.open(f"{C}/pages/tracy_usgs.png").convert("RGB")
    print("usgs figure", im.size)
    im.thumbnail((1800, 1400))
    im.save(f"{C}/pages/tracy_usgs_small.png")
