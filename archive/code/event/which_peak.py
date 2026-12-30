"""Which summit does the 26 Aug 2026 scar belong to? Copernicus DEM 30 m, read only (data/radar/dem30.tif is another track's file).

Tests, fixed before looking: (1) distance from the scar crown to each named summit, (2) uphill path of steepest ascent from many
points in the scar, (3) which summit is reached with the highest saddle (smallest descent), (4) named summit nearest along the ridge.
"""
import heapq
import json
import math

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform, transform_geom
from rasterio.windows import from_bounds

R = "./"
PEAKS = {"Langtang Lirung (7234 m)": (28.2561, 85.5169), "Tsangbu Ri / Kimshung (6781 m)": (28.27222, 85.55183)}
with rasterio.open(R + "data/radar/dem30.tif") as d:
    w = from_bounds(346000, 3122000, 366000, 3136000, d.transform).round_offsets().round_lengths()
    z, T, crs = d.read(1, window=w).astype(float), d.window_transform(w), d.crs


def rc(lat, lon):
    x, y = transform("EPSG:4326", crs, [lon], [lat])
    c, r = ~T * (x[0], y[0])
    return int(r), int(c)


def ll(r, c):
    x, y = T * (c + 0.5, r + 0.5)
    lon, lat = transform(crs, "EPSG:4326", [x], [y])
    return round(lat[0], 4), round(lon[0], 4)


def snap(r, c, k=8):
    s = z[r - k:r + k + 1, c - k:c + k + 1]
    i, j = np.unravel_index(np.argmax(s), s.shape)
    return r - k + i, c - k + j


g = json.load(open(R + "data/source.geojson"))["features"][0]["geometry"]
m = geometry_mask([transform_geom("EPSG:4326", crs, g)], z.shape, T, invert=True)
rr, cc = np.where(m)
top = np.argsort(z[rr, cc])[-1]
crown = (rr[top], cc[top])
print("scar pixels", len(rr), "crown", ll(*crown), "z", round(z[crown]))
tops = {}
for n, (la, lo) in PEAKS.items():
    p = snap(*rc(la, lo))
    tops[n] = p
    dx, dy = (p[1] - crown[1]) * 30, (crown[0] - p[0]) * 30
    print(f"{n}: DEM summit {ll(*p)} z {z[p]:.0f}; from crown {math.hypot(dx, dy) / 1000:.2f} km, bearing {math.degrees(math.atan2(dx, dy)) % 360:.0f} deg")


def climb(r, c, k=1):
    path = [(r, c)]
    while True:
        s = z[r - k:r + k + 1, c - k:c + k + 1]
        i, j = np.unravel_index(np.argmax(s), s.shape)
        if s[i, j] <= z[r, c]:
            return path
        r, c = r - k + i, c - k + j
        path.append((r, c))


for k in (1, 3, 5):  # search radius 30, 90, 150 m: larger steps over small bumps
    ends = {}
    for r, c in list(zip(rr, cc))[::5]:
        e = climb(r, c, k)[-1]
        ends[e] = ends.get(e, 0) + 1
    print(f"steepest ascent, {k * 30} m steps:", [(ll(*e), round(z[e]), n) for e, n in sorted(ends.items(), key=lambda x: -x[1])[:5]])


def saddle(a, b):
    """Highest possible lowest point on any path a->b."""
    best = np.full(z.shape, -1.0)
    best[a] = z[a]
    q = [(-z[a], a)]
    while q:
        v, (r, c) = heapq.heappop(q)
        v = -v
        if (r, c) == b:
            return v
        if v < best[r, c]:
            continue
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                y, x = r + i, c + j
                if 0 <= y < z.shape[0] and 0 <= x < z.shape[1]:
                    nv = min(v, z[y, x])
                    if nv > best[y, x]:
                        best[y, x] = nv
                        heapq.heappush(q, (-nv, (y, x)))


for n, p in tops.items():
    print(f"crown -> {n}: lowest point on best path {saddle(crown, p):.0f} m (crown {z[crown]:.0f})")
a, b = tops.values()
print(f"saddle between the two summits: {saddle(a, b):.0f} m")
# local summits >5400 m within 5 km of crown
rad = 10
for r in range(rad, z.shape[0] - rad):
    for c in range(rad, z.shape[1] - rad):
        if z[r, c] > 5400 and math.hypot(r - crown[0], c - crown[1]) * 30 < 4500 and z[r, c] == z[r - rad:r + rad + 1, c - rad:c + rad + 1].max():
            print("local top", ll(r, c), round(z[r, c]), f"{math.hypot(r - crown[0], c - crown[1]) * 0.03:.2f} km from crown")
