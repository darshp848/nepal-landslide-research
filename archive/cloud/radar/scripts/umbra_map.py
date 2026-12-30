"""Measure the radar headwall against the optical outline and map crack-like lines within 700 m behind it (Umbra, 1 Sep 2026)."""
import os

import cv2
import geopandas as gpd
import numpy as np
import pandas as pd
import scipy.ndimage as ndi
from shapely.geometry import LineString, Point, MultiPoint, shape
from rasterio.features import shapes
from rasterio.transform import from_origin

import umbra_ortho as U

D = U.D
o = np.load(D + "umbra_ortho_0901.npy")
R = U.RES
T = from_origin(U.OUT[0], U.OUT[3], R, R)
db = 10 * np.log10(ndi.uniform_filter(o, 3) + 100)
g = gpd.read_file(D + "source_refined.geojson").to_crs(32645)
scar = g[g.zone == "scar"].geometry.iloc[0]
# headwall top: the easternmost strong bright-to-dark step, per 10 m of northing, searched 100 m either side of the outline's east edge
rows = []
for y in range(3129900, 3130561, 10):
    r = int((U.OUT[3] - y) / R)
    inter = scar.intersection(LineString([(355600, y), (356300, y)]))
    xe = inter.bounds[2]
    c0, c1 = int((xe - 100 - U.OUT[0]) / R), int((xe + 100 - U.OUT[0]) / R)
    p = db[r - 2:r + 3].mean(0)
    st = np.array([p[c - 6:c].mean() - p[c + 1:c + 7].mean() for c in range(c0, c1)])
    c = c0 + int(np.argmax(st))
    rows.append((y, xe, U.OUT[0] + c * R, st.max()))
h = pd.DataFrame(rows, columns=["northing", "outline_edge_e", "radar_edge_e", "step_dB"])
h["radar_minus_outline_m"] = h.radar_edge_e - h.outline_edge_e
print(h.radar_minus_outline_m.describe(percentiles=[.05, .5, .95]).round(1).to_string(), "\nMAD sd", 1.48 * (h.radar_minus_outline_m - h.radar_minus_outline_m.median()).abs().median(), "step dB", h.step_dB.median())
# thin bright lines: Hessian ridge strength at 3 m scale on the dB image, long and narrow components kept
s = 1.5
L = ndi.gaussian_filter(db, s)
xx, yy, xy = ndi.gaussian_filter(db, s, order=(0, 2)), ndi.gaussian_filter(db, s, order=(2, 0)), ndi.gaussian_filter(db, s, order=(1, 1))
tmp = np.sqrt(((xx - yy) / 2) ** 2 + xy ** 2)
lam = (xx + yy) / 2 - tmp
ridge = -lam
head = LineString(list(zip(h.radar_edge_e.rolling(5, center=True, min_periods=1).median(), h.northing)))
X, Y = np.meshgrid(U.OUT[0] + (np.arange(o.shape[1]) + .5) * R, U.OUT[3] - (np.arange(o.shape[0]) + .5) * R)
hx = np.interp(Y, h.northing, h.radar_edge_e.rolling(5, center=True, min_periods=1).median())
behind = X - hx
zone = (behind > 20) & (behind < 700) & (Y > 3129700) & (Y < 3130700)
thr = 5 * 1.48 * np.median(np.abs(ridge[zone] - np.median(ridge[zone])))
lab, n = ndi.label((ridge > thr) & zone, np.ones((3, 3)))
out = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    q = lab[sl] == i
    if q.sum() < 12:
        continue
    r, c = np.nonzero(q)
    r, c = r + sl[0].start, c + sl[1].start
    e, nn = X[r, c], Y[r, c]
    w, v = np.linalg.eigh(np.cov(e, nn))
    ln, wd = 4 * np.sqrt(w[1]) * .866, 4 * np.sqrt(max(w[0], .1)) * .866
    if ln < 30 or ln / wd < 4:
        continue
    d = v[:, 1]
    out.append(dict(east=e.mean(), north=nn.mean(), length_m=ln, strike_deg=np.degrees(np.arctan2(d[0], d[1])) % 180, behind_headwall_m=behind[r, c].mean(),
                    geometry=LineString([(e.mean() - d[0] * ln / 2, nn.mean() - d[1] * ln / 2), (e.mean() + d[0] * ln / 2, nn.mean() + d[1] * ln / 2)])))
k = gpd.GeoDataFrame(out, crs=32645)
print(len(k), "lines;", "threshold", thr)
b = pd.cut(k.behind_headwall_m, [20, 120, 220, 320, 420, 520, 620, 700])
print(k.groupby(b, observed=False).agg(n=("length_m", "size"), total_m=("length_m", "sum"), strike=("strike_deg", "median")).round(0))
# belt next to the crown: within 250 m of the headwall and striking within 25 deg of it (headwall strikes N, 0 deg)
st = np.minimum(k.strike_deg, 180 - k.strike_deg)
k["crown_belt"] = (k.behind_headwall_m < 270) & (st < 25) & (k.north > 3130000) & (k.north < 3130560)
belt = k[k.crown_belt]
hull = belt.union_all().convex_hull
print("belt lines", len(belt), "total length", belt.length_m.sum().round(), "hull area m2", hull.area, "bounds", [round(x) for x in hull.bounds], "mean length", belt.length_m.mean(), "spacing", hull.area / belt.length_m.sum())
import rasterio
z = U.dem()
from rasterio.features import geometry_mask
m = geometry_mask([hull], z.shape, T, invert=True)
gy, gx = np.gradient(z, R)
print("belt elevation", z[m].min(), z[m].max(), "mean slope", np.degrees(np.arctan(np.hypot(gx, gy)))[m].mean())
k["zone"] = np.where(k.crown_belt, "line in crown belt", "other line")
res = os.environ.get("RADAR_OUT", "../")
f = pd.concat([k[["zone", "length_m", "strike_deg", "behind_headwall_m", "geometry"]], gpd.GeoDataFrame([dict(zone="radar headwall top", geometry=head), dict(zone="crown belt hull", geometry=hull)], crs=32645)])
gpd.GeoDataFrame(f, crs=32645).to_crs(4326).to_file(res + "umbra_scar_and_cracks.geojson", driver="GeoJSON")
h.to_csv(res + "umbra_headwall.csv", index=False, float_format="%.1f")
