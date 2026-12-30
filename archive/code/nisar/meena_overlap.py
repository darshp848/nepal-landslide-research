"""Overlap of the published source zone (Meena 2026, CC BY 4.0) with our scar, patch and glacier outlines. Reads vector data only."""
import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin

import lib

g = gpd.read_file(f"{lib.D}/ext_meena_zenodo_22730419/files/inventory/candidates_attributed.gpkg")
print(len(g), "zones,", g.crs, "| columns", list(g.columns))
g = g.to_crs(32645)
s = gpd.read_file(lib.SRC).to_crs(32645)
scar = s[s.zone == "scar"].geometry.union_all()
g["km_to_scar"] = g.distance(scar) / 1000
k = g.sort_values("km_to_scar").head(6)
print(k.drop(columns="geometry").to_string())
x, y = np.arange(353000, 358500, 10) + 5, 3132500 - np.arange(0, 5000, 10) - 5
tr, shp = from_origin(353000, 3132500, 10, 10), (len(y), len(x))
m = lambda geo: ~geometry_mask(geo, shp, tr)
S, R = m([scar]), m(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry)
p = np.load(f"{lib.D}/patch_mask.npz")
X, Y = np.meshgrid(x, y)
ci, ri = np.round((X - p["x"][0]) / 5).astype(int), np.round((p["y"][0] - Y) / 5).astype(int)
ok = (ci >= 0) & (ci < 1200) & (ri >= 0) & (ri < 1200)
P = np.zeros(shp, bool)
P[ok] = p["patch"][ri[ok], ci[ok]]
for i, q in k.iterrows():
    Z = m([q.geometry])
    if not Z.any():
        continue
    print(f"zone {i}: area {Z.sum() * 1e-4:.2f} km2, {q.km_to_scar:.2f} km from scar; inside scar {(Z & S).sum() / Z.sum():.2f}, inside RGI 7 {(Z & R).sum() / Z.sum():.2f}, "
          f"scar rock {(Z & S & ~R).sum() / Z.sum():.2f}, scar glacier {(Z & S & R).sum() / Z.sum():.2f}; covers {(Z & S).sum() / S.sum():.2f} of the scar and {(Z & P).sum() / P.sum():.2f} of our patch")
