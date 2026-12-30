"""Slope units: divide the steep, high ground into half-basins.

Written method (default settings in P):
 1. Smooth the 30 m elevation model lightly (Gaussian, 1 pixel) and fill its pits (priority flood).
 2. Route water downhill (D8). A stream is any cell draining at least `stream_km2`.
 3. Label every other cell by the stream link it first reaches and the bank it arrives from: left, right or head.
    That gives half-basins, the usual building block of slope units (Carrara 1991; Alvioli et al. 2016).
    Heads (cirques) face several ways, so they are split again into four 90-degree sectors of the smoothed aspect.
 4. Keep ground steeper than `min_slope` above `min_elev`; join neighbours into connected pieces.
 5. Pieces under `min_km2` go to the neighbour with the longest shared border; those with none are dropped.
 6. Keep a unit if it holds at least `core_km2` of the radar track's ground (over 30 degrees above 4000 m).
 7. ID = SU- plus the 10 m MGRS square of the unit's anchor, the pixel deepest inside the unit (first in reading order if tied).
"""
import heapq
import json
import os
import sys

import numba as nb
import numpy as np
import rasterio
from scipy import ndimage as ndi

D = os.environ.get("RADAR_DATA", "./data/")
K = os.environ.get("CAT_DATA", "./data/")
BOX = (255000, 3080000, 455000, 3180000)
P = dict(stream_km2=1.0, min_slope=20.0, min_elev=3500.0, min_km2=0.1, core_km2=0.05)
DR = np.array([-1, -1, -1, 0, 0, 1, 1, 1])
DC = np.array([-1, 0, 1, -1, 1, -1, 0, 1])


@nb.njit(cache=True)
def fill(z):
    """Priority flood with a tiny gradient, so that every cell has a way down to the edge."""
    H, W = z.shape
    f = z.astype(np.float64).copy()
    done = np.zeros((H, W), nb.boolean)
    h = [(0.0, 0)]
    h.clear()
    for r in range(H):
        for c in range(W):
            if r == 0 or c == 0 or r == H - 1 or c == W - 1:
                heapq.heappush(h, (f[r, c], r * W + c))
                done[r, c] = True
    while h:
        v, i = heapq.heappop(h)
        r, c = i // W, i % W
        for k in range(8):
            a, b = r + DR[k], c + DC[k]
            if 0 <= a < H and 0 <= b < W and not done[a, b]:
                done[a, b] = True
                if f[a, b] <= v:
                    f[a, b] = v + 1e-5
                heapq.heappush(h, (f[a, b], a * W + b))
    return f


@nb.njit(cache=True)
def d8(f):
    H, W = f.shape
    rc = np.full(H * W, -1, np.int32)
    for r in range(H):
        for c in range(W):
            best = 0.0
            for k in range(8):
                a, b = r + DR[k], c + DC[k]
                if 0 <= a < H and 0 <= b < W:
                    s = (f[r, c] - f[a, b]) / (1.0 if DR[k] == 0 or DC[k] == 0 else 1.4142135623730951)
                    if s > best:
                        best = s
                        rc[r * W + c] = a * W + b
    return rc


@nb.njit(cache=True)
def accumulate(rc, order):
    a = np.ones(rc.size, np.int32)
    for i in order:
        if rc[i] >= 0:
            a[rc[i]] += a[i]
    return a


@nb.njit(cache=True)
def links(rc, order, acc, A0, W):
    """Stream link per stream cell and, for every other cell, link and bank (0 head, 1 left, 2 right)."""
    n = rc.size
    st = acc >= A0
    nin = np.zeros(n, np.int8)
    up = np.full(n, -1, np.int32)
    for i in range(n):
        if st[i] and rc[i] >= 0:
            nin[rc[i]] += 1
            if up[rc[i]] < 0 or acc[i] > acc[up[rc[i]]]:
                up[rc[i]] = i
    link = np.full(n, -1, np.int32)
    for i in order:                       # high to low: a link starts at a source or below a confluence
        if st[i]:
            if nin[i] == 1:
                link[i] = link[up[i]]
            else:
                link[i] = i
    side = np.zeros(n, np.int8)
    lab = np.full(n, -1, np.int32)
    for k in range(n - 1, -1, -1):        # low to high: inherit from the cell below
        i = order[k]
        j = rc[i]
        if st[i]:
            lab[i], side[i] = link[i], 1
        elif j >= 0:
            if not st[j]:
                lab[i], side[i] = lab[j], side[j]
            else:
                lab[i] = link[j]
                if nin[j] == 0:
                    side[i] = 0
                else:
                    d = rc[j]
                    u = up[j]
                    if d < 0:
                        d = j
                    r, c = j // W, j % W
                    vx, vy = d % W - u % W, -(d // W - u // W)
                    px, py = i % W - c, -(i // W - r)
                    side[i] = 1 if vx * py - vy * px > 0 else 2
    return lab, side, st


def merge_small(lab, minpx):
    """Give each piece under minpx to the neighbour with the longest shared border, smallest first; repeat until none can move."""
    for _ in range(12):
        n = np.bincount(lab.ravel())
        small = (n < minpx) & (n > 0)
        small[0] = False
        if not small.any():
            break
        a = np.concatenate([lab[:, :-1].ravel(), lab[:-1].ravel()])
        b = np.concatenate([lab[:, 1:].ravel(), lab[1:].ravel()])
        q = (a != b) & (a > 0) & (b > 0)
        a, b = np.r_[a[q], b[q]], np.r_[b[q], a[q]]
        s = small[a]
        a, b = a[s], b[s]
        if not len(a):
            break
        key, cnt = np.unique(a.astype(np.int64) * len(n) + b, return_counts=True)
        a, b = key // len(n), key % len(n)
        o = np.lexsort((b, -n[b], -cnt, a))
        a, b = a[o], b[o]
        f = np.r_[True, a[1:] != a[:-1]]
        m = np.arange(len(n))
        for i, j in sorted(zip(a[f], b[f]), key=lambda t: (n[t[0]], t[0])):
            while m[j] != j:
                j = m[j]
            if j != i:
                m[i] = j
        for i in range(len(m)):
            j = i
            while m[j] != j:
                j = m[j]
            m[i] = j
        lab = m[lab]
    n = np.bincount(lab.ravel())
    bad = n < minpx
    lab = np.where(bad[lab], 0, lab)
    return lab


def mgrs10(x, y):
    """MGRS square of 10 m for zone 45R (this window only)."""
    x, y = int(x), int(y)
    col = "STUVWXYZ"[x // 100000 - 1]
    row = "ABCDEFGHJKLMNPQRSTUV"[(y // 100000) % 20]
    return f"45R{col}{row}{x % 100000 // 10:04d}{y % 100000 // 10:04d}"


def flow():
    """Routing on the full elevation model (window plus 15 km margin); cached because it never changes."""
    p = K + "flow.npz"
    if os.path.exists(p):
        q = np.load(p)
        return {k: q[k] for k in q.files}
    with rasterio.open(D + "dem30.tif") as s:
        z, T = s.read(1).astype("float64"), s.transform
    f = fill(ndi.gaussian_filter(z, 1.0))
    rc = d8(f)
    order = np.argsort(-f.ravel(), kind="stable").astype(np.int32)
    acc = accumulate(rc, order)
    np.savez(p, rc=rc, order=order, acc=acc, shape=np.array(z.shape), T=np.array(T)[:6])
    return dict(rc=rc, order=order, acc=acc, shape=np.array(z.shape), T=np.array(T)[:6])


def window(T, shape):
    c0, r0 = int(round((BOX[0] - T[2]) / 30)), int(round((T[5] - BOX[3]) / 30))
    return np.s_[r0:r0 + (BOX[3] - BOX[1]) // 30, c0:c0 + (BOX[2] - BOX[0]) // 30]


def build(par=None, how="halfbasin"):
    par = {**P, **(par or {})}
    F = flow()
    H, W = F["shape"]
    w = window(F["T"], F["shape"])
    t = np.load(D + "terrain_box.npz")
    z, slope = t["z"], t["slope"]
    ground = (slope >= par["min_slope"]) & (z >= par["min_elev"])
    core = (slope > 30) & (z > 4000)
    if how == "halfbasin":
        lab, side, st = links(F["rc"], F["order"], F["acc"], par["stream_km2"] / 9e-4, W)
        lab, side = lab.reshape(H, W)[w].astype(np.int64), side.reshape(H, W)[w].astype(np.int64)
        zs = ndi.gaussian_filter(z, 5)
        gy, gx = np.gradient(zs)
        asp = np.degrees(np.arctan2(-gx, gy)) % 360
        sec = (np.floor(((asp + 45) % 360) / 90)).astype(np.int64)
        key = lab * 8 + np.where(side == 0, 3 + sec, side)
    else:                                                    # plain squares, the crude alternative
        s = int(how)
        r, c = np.mgrid[0:z.shape[0], 0:z.shape[1]]
        key = (r * 30 // s) * 100000 + c * 30 // s
    key = np.where(ground, key + 1, 0)
    _, k = np.unique(key, return_inverse=True)
    k = k.reshape(key.shape)
    # connected pieces of equal label: label right/down links with a union over equal neighbours
    pieces = components(k.astype(np.int32))
    lab = merge_small(pieces, int(round(par["min_km2"] / 9e-4)))
    keep = np.bincount(lab.ravel(), weights=core.ravel()) * 9e-4 >= par["core_km2"]
    keep[0] = False
    lab = np.where(keep[lab], lab, 0)
    # number the units by their anchor, so that numbering does not depend on internal order
    u, first = np.unique(lab, return_index=True)
    dist = np.zeros(lab.shape, "float32")
    sl = ndi.find_objects(lab)
    anchor = {}
    for i in u[u > 0]:
        s = sl[i - 1]
        m = np.pad(lab[s] == i, 1)
        d = ndi.distance_transform_edt(m)[1:-1, 1:-1]
        a = np.unravel_index(np.argmax(d), d.shape)
        anchor[i] = (s[0].start + a[0], s[1].start + a[1])
    ids = {i: "SU-" + mgrs10(BOX[0] + a[1] * 30 + 15, BOX[3] - a[0] * 30 - 15) for i, a in anchor.items()}
    order = sorted(ids, key=lambda i: ids[i])
    m = np.zeros(lab.max() + 1, np.int32)
    for n, i in enumerate(order):
        m[i] = n + 1
    names = [ids[i] for i in order]
    assert len(set(names)) == len(names), "two units share an ID"
    return m[lab], names, np.array([anchor[i] for i in order])


@nb.njit(cache=True)
def components(k):
    H, W = k.shape
    p = np.arange(H * W)

    def find(i):
        while p[i] != i:
            p[i] = p[p[i]]
            i = p[i]
        return i
    for r in range(H):
        for c in range(W):
            if k[r, c] > 0:
                for a, b in ((r - 1, c), (r, c - 1)):
                    if a >= 0 and b >= 0 and k[a, b] == k[r, c]:
                        i, j = find(r * W + c), find(a * W + b)
                        if i != j:
                            p[max(i, j)] = min(i, j)
    out = np.zeros((H, W), np.int32)
    num = np.zeros(H * W, np.int32)
    n = 0
    for r in range(H):
        for c in range(W):
            if k[r, c] > 0:
                i = find(r * W + c)
                if num[i] == 0:
                    n += 1
                    num[i] = n
                out[r, c] = num[i]
    return out


if __name__ == "__main__":
    lab, names, anc = build()
    np.savez_compressed(K + "units.npz", lab=lab, names=np.array(names), anchor=anc)
    n = np.bincount(lab.ravel())[1:] * 9e-4
    t = np.load(D + "terrain_box.npz")
    core = (t["slope"] > 30) & (t["z"] > 4000)
    print(len(names), "units; km2 median %.2f, 5-95 %% %.2f-%.2f, max %.2f; total %.0f" % (np.median(n), *np.percentile(n, [5, 95]), n.max(), n.sum()))
    print("share of the steep high ground inside a unit: %.1f %%" % (100 * (core & (lab > 0)).sum() / core.sum()))
