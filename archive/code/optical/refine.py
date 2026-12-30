"""Refined source outline: detachment scar (hand-digitised), scoured path, and deposit corridor (change detection)."""
import json
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import DATA, FIG, catalogue, dem_on, grid, read, rgb
from pyproj import Transformer
from rasterio.features import rasterize, shapes
from scipy import ndimage as ndi
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import transform, unary_union

# digitised on S2C 2026-10-01, S2C 2026-10-21 and S2C 2026-09-28 at 10 m (UTM 45N, km)
SCAR = [(354.93, 3129.62), (355.10, 3129.62), (355.24, 3129.50), (355.34, 3129.62), (355.52, 3129.72), (355.74, 3129.71),
        (355.80, 3129.78), (355.85, 3129.90), (355.86, 3130.20), (355.86, 3130.58), (355.76, 3130.62), (355.58, 3130.60),
        (355.35, 3130.53), (355.18, 3130.42), (355.05, 3130.25), (354.98, 3130.05), (354.93, 3129.85)]
BENCH = [(354.36, 3129.72), (354.50, 3129.62), (354.75, 3129.60), (354.93, 3129.62), (354.93, 3129.85), (354.98, 3130.05),
         (355.05, 3130.25), (355.18, 3130.42), (355.00, 3130.40), (354.80, 3130.32), (354.66, 3130.36), (354.45, 3130.28),
         (354.36, 3130.15), (354.30, 3130.00)]
# loose corridor inside which the deposit mask is trusted
CORR = [(354.40, 3130.30), (354.30, 3129.75), (353.85, 3129.95), (352.90, 3131.20), (351.70, 3132.70), (351.20, 3134.10), (349.8, 3134.50),
        (347.0, 3134.70), (345.0, 3134.00), (344.5, 3132.6), (343.0, 3131.0), (343.0, 3131.9), (344.0, 3133.0), (344.0, 3134.8), (347.0, 3135.7),
        (349.0, 3136.1), (351.9, 3135.9), (352.3, 3134.9), (353.3, 3132.9), (354.3, 3131.4)]
poly = lambda p: Polygon([(x * 1e3, y * 1e3) for x, y in p])
scar, bench, corr = poly(SCAR), poly(BENCH), poly(CORR)

B = (343000, 3128400, 357000, 3139400)
rows = {r["id"]: r for r in catalogue()}
pre, post = rows["S2C_45RUM_20260812_0_L2A"], rows["S2C_45RUM_20261001_0_L2A"]
bands = ("red", "green", "blue", "nir")
with ThreadPoolExecutor(8) as ex:
    a = list(ex.map(lambda q: read(q[0]["href"][q[1]], B, 20), [(r, c) for r in (pre, post) for c in bands]))
P, Q = a[:4], a[4:]
T, sh = grid(B, 20)
nd = lambda A: (A[3] - A[0]) / (A[3] + A[0] + 1)
inside = rasterize([corr], sh, transform=T).astype(bool)
grey = (nd(Q) < 0.17) & ((Q[0] + Q[1] + Q[2]) / 3 < 5000) & inside
grey = ndi.binary_fill_holes(ndi.binary_closing(ndi.binary_opening(grey), iterations=2))
lab, n = ndi.label(grey)
grey = lab == np.argmax(ndi.sum(grey, lab, range(1, n + 1))) + 1
new = grey & (nd(P) - nd(Q) > 0.2)
dep = unary_union([shape(s) for s, v in shapes(grey.astype("u1"), mask=grey, transform=T)]).difference(scar).difference(bench)

b = (352600, 3128600, 356800, 3131400)
d10 = dem_on(b)
T10, sh10 = grid(b)
ll = Transformer.from_crs(32645, 4326, always_xy=True).transform
gy, gx = np.gradient(ndi.gaussian_filter(d10, 2), 10)
notes = {
    "scar": "Head and side walls hand-digitised on three clear post scenes, +-20 m (2 pixels) horizontally. The toe (west edge) is a "
            "judgement: failed cliff and scoured bench merge there, +-100 m. No post-event DEM was used.",
    "path": "Formerly vegetated bench below the cliff, now striated grey. +-50 m. Whether it was scoured, buried or itself failed is not "
            "resolvable from these images.",
    "deposit": "Bare grey ground on 2026-10-01 inside a hand-drawn valley corridor, 20 m pixels, +-40 m. Includes river bed and old glacier "
               "debris that were already bare, so area is an UPPER bound; new_bare_km2 (green on 2026-08-12, bare now) is the LOWER "
               "bound. Cut off at 343000 E, 3131000 N: deposits and flood damage continue downstream."}
feats = []
for name, g in (("scar", scar), ("path", bench), ("deposit", dep)):
    k = rasterize([g], sh10, transform=T10).astype(bool)
    pr = dict(zone=name, area_km2=round(g.area / 1e6, 3), uncertainty=notes[name],
              method="NDVI/brightness mask in corridor" if name == "deposit" else "hand-digitised",
              centroid_utm45n=[round(g.centroid.x), round(g.centroid.y)], crs_note="geometry in EPSG:4326")
    if name == "deposit":
        pr["new_bare_km2"] = round(float(new.sum()) * 4e-4, 2)
    else:
        pr.update(z_min=float(d10[k].min().round()), z_max=float(d10[k].max().round()),
                  mean_slope_deg=float(np.degrees(np.arctan(np.hypot(gx, gy)))[k].mean().round(1)),
                  aspect_deg=round(float(np.degrees(np.arctan2(-gx[k].mean(), gy[k].mean())) % 360)))
    print(json.dumps(pr))
    feats.append({"type": "Feature", "properties": pr, "geometry": mapping(transform(ll, g))})
print("scar area if every edge moves 20 m:", round(scar.buffer(-20).area / 1e6, 2), round(scar.buffer(20).area / 1e6, 2),
      "km2; mean vertical thickness for 110 Mm3:", round(110 / (scar.area / 1e6)), "m")
json.dump({"type": "FeatureCollection", "features": feats}, open(f"{DATA}/source_refined.geojson", "w"), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(21, 8.6))
for a_, A, t in ((ax[0], P, "2026-08-12 (before)"), (ax[1], Q, "2026-10-01 (after)")):
    a_.imshow(rgb(*A[:3], top=7000), extent=[B[0] / 1e3, B[2] / 1e3, B[1] / 1e3, B[3] / 1e3])
    a_.set_title(f"Sentinel-2 {t}")
    a_.set_xlabel("UTM 45N easting, km")
    for g, c, l in ((dep, "cyan", "deposit corridor"), (bench, "orange", "path"), (scar, "red", "scar")):
        for i, p in enumerate(getattr(g, "geoms", [g])):
            a_.plot(np.array(p.exterior.xy[0]) / 1e3, np.array(p.exterior.xy[1]) / 1e3, color=c, lw=1, label=l if i == 0 else None)
    a_.legend(loc="upper left")
plt.tight_layout()
plt.savefig(f"{FIG}/optical_source_zones.png", dpi=65)
