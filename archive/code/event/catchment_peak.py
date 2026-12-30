"""Upslope catchment of the scar (priority-flood fill + D8, Copernicus DEM 30 m) and which summit it belongs to.
Test fixed before running: every cell draining into the scar is assigned to the summit whose block it lies on, using the
lowest point of the ridge between the two summits as the dividing line (steepest climb with 150 m steps, and plain distance)."""
import heapq
import json
import math

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform, transform_geom
from rasterio.windows import from_bounds

R = "./"
with rasterio.open(R + "data/radar/dem30.tif") as d:
    w = from_bounds(348000, 3123000, 364000, 3136000, d.transform).round_offsets().round_lengths()
    z, T, crs = d.read(1, window=w).astype(float), d.window_transform(w), d.crs
H, W = z.shape
N8 = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


def rc(lat, lon, k=8):
    x, y = transform("EPSG:4326", crs, [lon], [lat])
    c, r = ~T * (x[0], y[0])
    r, c = int(r), int(c)
    s = z[r - k:r + k + 1, c - k:c + k + 1]
    i, j = np.unravel_index(np.argmax(s), s.shape)
    return r - k + i, c - k + j


def ll(r, c):
    lon, lat = transform(crs, "EPSG:4326", *[[v] for v in T * (c + 0.5, r + 0.5)])
    return round(lat[0], 4), round(lon[0], 4)


# flood from the edges; the parent of each cell is the cell it drains to
seen = np.zeros(z.shape, bool)
parent = np.full(z.shape + (2,), -1)
order, q = [], []
for r in range(H):
    for c in range(W):
        if r in (0, H - 1) or c in (0, W - 1):
            heapq.heappush(q, (z[r, c], r, c))
            seen[r, c] = True
while q:
    v, r, c = heapq.heappop(q)
    order.append((r, c))
    for i, j in N8:
        y, x = r + i, c + j
        if 0 <= y < H and 0 <= x < W and not seen[y, x]:
            seen[y, x] = True
            parent[y, x] = (r, c)
            heapq.heappush(q, (max(v, z[y, x]), y, x))
g = json.load(open(R + "data/source.geojson"))["features"][0]["geometry"]
scar = geometry_mask([transform_geom("EPSG:4326", crs, g)], z.shape, T, invert=True)
up = scar.copy()
for r, c in order:
    p = parent[r, c]
    if p[0] >= 0 and up[p[0], p[1]]:
        up[r, c] = True
only = up & ~scar
lir, tsa = rc(28.2561, 85.5169), rc(28.27222, 85.55183)
rr, cc = np.where(only)
i = np.argmax(z[rr, cc])
print(f"catchment above scar {only.sum() * 900 / 1e6:.2f} km2; highest cell {ll(rr[i], cc[i])} {z[rr[i], cc[i]]:.0f} m")


def climb(r, c, k=5):
    while True:
        a, b = max(r - k, 0), max(c - k, 0)
        s = z[a:r + k + 1, b:c + k + 1]
        i, j = np.unravel_index(np.argmax(s), s.shape)
        if s[i, j] <= z[r, c]:
            return r, c
        r, c = a + i, b + j


res = {}
for r, c in zip(rr, cc):
    e = climb(r, c)
    n = min((("Lirung", lir), ("Tsangbu Ri", tsa)), key=lambda t: math.dist(e, t[1]))
    n = n[0] if math.dist(e, n[1]) * 30 < 400 else f"other {ll(*e)} {z[e]:.0f} m"
    res[n] = res.get(n, 0) + 1
print("climb ends:", {k: f"{v / len(rr):.0%}" for k, v in res.items()})
near = np.hypot(rr - tsa[0], cc - tsa[1]) < np.hypot(rr - lir[0], cc - lir[1])
print(f"nearer Tsangbu Ri: {near.mean():.0%}")
for n, p in (("Lirung", lir), ("Tsangbu Ri", tsa)):
    dd = np.hypot(rr - p[0], cc - p[1]).min() * 30
    print(f"{n} summit {ll(*p)} {z[p]:.0f} m; in catchment: {bool(up[p])}; nearest catchment cell {dd:.0f} m away")
