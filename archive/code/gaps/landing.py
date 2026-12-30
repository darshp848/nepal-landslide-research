"""Where could a drone set a sensor down? Slope of the ground on and around the Langtang scar, and on steep ice-near ground in general.
Descriptive only, no pass mark. 30 m terrain made before the collapse: it smooths ledges and cliffs smaller than about 60 m."""
import json, pathlib
import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from scipy import ndimage as ndi

R = pathlib.Path(__file__).resolve().parents[2]
d = rasterio.open(R / "data/radar/dem30.tif"); Z = d.read(1).astype("f4"); s = d.transform.a
gy, gx = np.gradient(Z, s); S = np.degrees(np.arctan(np.hypot(gx, gy)))
g = json.load(open(R / "code/cloud/packet_oldphotos/optical_scar_outline.geojson", encoding="utf-8"))
crs = (g.get("crs") or {}).get("properties", {}).get("name", "EPSG:4326")
print("zones:", [f["properties"].get("zone") for f in g["features"]], "|", crs)
sh = [transform_geom(crs, d.crs, f["geometry"]) for f in g["features"] if f["properties"].get("zone") == "scar"]
M = rasterize([(x, 1) for x in sh], out_shape=Z.shape, transform=d.transform, fill=0, dtype="uint8") == 1
print(f"scar: {M.sum()*s*s/1e6:.2f} km2, height {Z[M].min():.0f} to {Z[M].max():.0f} m, slope median {np.median(S[M]):.0f} deg")
for a in (20, 25, 30, 35):
    print(f"  ground flatter than {a} deg inside the scar: {np.mean(S[M] < a):.0%}")
# distance from the scar to ground under 25 deg, and the stable opposite side is not judged here
far = ndi.distance_transform_edt(~(S < 25)) * s
print(f"  distance from a scar cell to ground under 25 deg: median {np.median(far[M]):.0f} m, worst tenth {np.percentile(far[M], 90):.0f} m")
hi = (S >= 30) & (Z > 4500)
print(f"all steep ground above 4,500 m on this map ({hi.sum()*s*s/1e6:.0f} km2): ground under 25 deg within 100 m for {np.mean(far[hi] <= 100):.0%}, within 200 m for {np.mean(far[hi] <= 200):.0%}")
rho = lambda h: (1 - 2.25577e-5 * h) ** 4.2559
print("air as dense as at sea level:", {h: f"{rho(h):.0%}" for h in (4000, 5000, 6000, 6600)})
