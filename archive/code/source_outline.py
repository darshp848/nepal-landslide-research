"""First-pass source footprint from ice loss + darkening; writes data/source.geojson."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pyproj import Transformer
from rasterio.features import shapes
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.geometry import mapping, shape
from shapely.ops import transform, unary_union

ROOT = "."
z = np.load(f"{ROOT}/data/s2_prepost.npz")
P, Q, dem, b = z["pre"], z["post"], z["dem"], z["bounds"]
T = from_origin(b[0], b[3], 10, 10)
ndsi = lambda A: (A[1] - A[4]) / (A[1] + A[4] + 1)
d = ndsi(Q) - ndsi(P)
rows, cols = np.indices(d.shape)
X, Y = b[0] + 10 * cols + 5, b[3] - 10 * rows - 5
box = (X > 353000) & (X < 356100) & (Y > 3129200) & (Y < 3130900) & (dem > 4300)
m = ndi.binary_closing(ndi.binary_opening((d < -0.35) & box, iterations=1), iterations=4)
lab, n = ndi.label(m)
sizes = ndi.sum(m, lab, range(1, n + 1))
for i in np.argsort(sizes)[::-1][:4]:
    k = lab == i + 1
    print("blob", int(sizes[i]) * 100 / 1e6, "km2; centre", X[k].mean().round(), Y[k].mean().round(), "z", dem[k].min().round(), dem[k].max().round())
src = lab == np.argmax(sizes) + 1
gy, gx = np.gradient(dem, 10)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
asp = np.degrees(np.arctan2(-gx[src].mean(), gy[src].mean())) % 360
geom = unary_union([shape(s) for s, v in shapes(src.astype("u1"), mask=src, transform=T)])
ll = Transformer.from_crs(32645, 4326, always_xy=True).transform
g = transform(ll, geom)
props = {"area_km2": geom.area / 1e6, "z_min": float(dem[src].min()), "z_max": float(dem[src].max()),
         "mean_slope_deg": float(slope[src].mean()), "aspect_deg": float(asp), "centroid_lonlat": [g.centroid.x, g.centroid.y],
         "centroid_utm45n": [geom.centroid.x, geom.centroid.y], "method": "S2 NDSI loss 2025-11-17 to 2026-10-26, first pass"}
print(json.dumps(props, indent=1))
json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props, "geometry": mapping(g)}]},
          open(f"{ROOT}/data/source.geojson", "w"))

sl = (slice(int((b[3] - 3131400) / 10), int((b[3] - 3128600) / 10)), slice(int((352600 - b[0]) / 10), int((356800 - b[0]) / 10)))
fig, ax = plt.subplots(1, 2, figsize=(20, 7))
for a, A in zip(ax, (P, Q)):
    a.imshow(np.clip(np.moveaxis(A[:3], 0, -1)[sl] / 6000, 0, 1) ** 0.6, extent=[352.6, 356.8, 3128.6, 3131.4])
    a.contour(X[sl] / 1000, Y[sl] / 1000, dem[sl], levels=np.arange(3600, 6800, 200), colors="yellow", linewidths=0.5)
    a.contour(X[sl] / 1000, Y[sl] / 1000, src[sl], levels=[0.5], colors="red")
plt.tight_layout()
plt.savefig(f"{ROOT}/figures/source_outline.png", dpi=70)
