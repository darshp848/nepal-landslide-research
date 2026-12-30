"""Layover, shadow, foreshortening and downslope sensitivity for Sentinel-1 and NISAR over central Nepal.

Range lines are straight lines in UTM. Along each line the slant range and look angle are computed on a sphere:
  R^2 = Rs^2 + (Re+h)^2 - 2 Rs (Re+h) cos(psi),  tan(look) = (Re+h) sin(psi) / (Rs - (Re+h) cos(psi))
Shadow: look angle not above the running maximum from near range. Layover: slant range shared with another lit point.
"""
import json
import os
import sys

import numpy as np
import rasterio
from pyproj import Transformer
from scipy.ndimage import map_coordinates

D = os.environ.get("RADAR_DATA", "./data/")
RE = 6373.5e3
UT = Transformer.from_crs(4326, 32645, always_xy=True)
STEP = 30.0


def psi_of(theta, rs):
    return theta - np.arcsin(RE / rs * np.sin(theta))


def geoms():
    """Each geometry: unit look vector u (UTM east, north; from sensor to ground), near line p0 (point) and psi0 there, Rs, swath width."""
    out = {}
    byorb = {}
    for g in json.load(open(D + "s1_grids.json")):
        byorb.setdefault(g["orbit"], []).append(g)
    for o, gs in byorb.items():
        P, U = [], []
        for g in gs:
            a = np.array(g["pts"])
            x, y = UT.transform(a[:, 1], a[:, 0])
            # points come line by line; range lines run along increasing incidence
            brk = np.where(np.diff(a[:, 2]) < 0)[0] + 1
            for s in np.split(np.arange(len(a)), brk):
                if len(s) > 5:
                    c = np.array([x[s[-1]] - x[s[0]], y[s[-1]] - y[s[0]]])
                    lat = a[s, 0].mean()
                    if 27.3 < lat < 29.2:
                        U.append(c / np.hypot(*c))
            P.append(np.c_[x, y, np.radians(a[:, 2]), a[:, 0]])
        u = np.mean(U, 0)
        u /= np.hypot(*u)
        P = np.vstack(P)
        P = P[(P[:, 3] > 27.0) & (P[:, 3] < 29.5)]
        rng, az = P[:, 0] * u[0] + P[:, 1] * u[1], P[:, 0] * -u[1] + P[:, 1] * u[0]
        # pick the satellite radius that makes psi*Re match ground range with unit slope
        best = None
        for H in np.arange(680e3, 730e3, 2e3):
            gr = psi_of(P[:, 2], RE + H) * RE
            A = np.c_[np.ones_like(rng), az, az ** 2]
            c, *_ = np.linalg.lstsq(A, gr - rng, rcond=None)
            res = (gr - rng - A @ c).std()
            if best is None or res < best[0]:
                best = (res, H, c)
        res, H, c = best
        near = np.degrees(P[:, 2].min()), np.degrees(P[:, 2].max())
        # swath edges along range, as linear functions of azimuth, from near/far grid points
        lo, hi = [], []
        order = np.argsort(az)
        for s in np.array_split(order, 12):
            lo.append((az[s].mean(), rng[s].min()))
            hi.append((az[s].mean(), rng[s].max()))
        ln = np.polyfit(*np.array(lo).T, 1)
        lf = np.polyfit(*np.array(hi).T, 1)
        d = {12: "A", 85: "A", 158: "A", 19: "D", 121: "D"}[o]
        out[f"S1_{o}{d}"] = dict(u=u, Rs=RE + H, c=c, ln=ln, lf=lf, res=res, inc=near)
    fp = json.load(open(D + "nisar_footprints.json"))
    RsN = RE + 747e3 + 0
    pn = psi_of(np.radians(33.88), RsN)
    seen = {}
    for k, v in fp.items():
        t, d = k.split("_")[:2]
        seen.setdefault(t + d, []).append(np.array(v["geom"][0][:4]))
    for k, qs in seen.items():
        N, F, U = [], [], []
        for q in qs:
            x, y = UT.transform(q[:, 0], q[:, 1])
            p = np.c_[x, y]
            # near edge: east side for ascending (looks west), west side for descending (looks east)
            lon = q[:, 0]
            idx = np.arange(4)
            # split the ring into its two long along-track edges: edges 0-1/2-3 or 1-2/3-0; along-track edges run mostly north-south
            e = [np.abs(p[(i + 1) % 4] - p[i]) for i in range(4)]
            i0 = 0 if e[0][1] / (e[0][0] + 1) > e[1][1] / (e[1][0] + 1) else 1
            E1, E2 = [i0, i0 + 1], [(i0 + 2) % 4, (i0 + 3) % 4]
            east, west = (E1, E2) if lon[E1].mean() > lon[E2].mean() else (E2, E1)
            nr, fr = (east, west) if k.endswith("A") else (west, east)
            nr = sorted(nr, key=lambda i: -p[i, 1])
            fr = sorted(fr, key=lambda i: -p[i, 1])
            for i, j in zip(nr, fr):
                c = p[j] - p[i]
                U.append(c / np.hypot(*c))
            N += [p[i] for i in nr]
            F += [p[i] for i in fr]
        u = np.mean(U, 0)
        u /= np.hypot(*u)
        N, F = np.array(N), np.array(F)
        rn, an = N @ u, N @ [-u[1], u[0]]
        rf, af = F @ u, F @ [-u[1], u[0]]
        ln, lf = np.polyfit(an, rn, 1), np.polyfit(af, rf, 1)
        width = np.mean(np.polyval(lf, af) - np.polyval(ln, af))
        far = pn + width / RE
        # psi*Re = rng + c0 + c1*az, with psi = pn on the near edge
        c = np.array([pn * RE - ln[1], -ln[0], 0.0])
        lk = np.arctan2(RE * np.sin(far), RsN - RE * np.cos(far))
        out[f"NI_{k}"] = dict(u=u, Rs=RsN, c=c, ln=ln, lf=lf, res=width, inc=(33.88, np.degrees(lk + far)))
    return out


def psi_grid(g, x, y):
    u = g["u"]
    r, a = x * u[0] + y * u[1], -x * u[1] + y * u[0]
    psi = (r + g["c"][0] + g["c"][1] * a + g["c"][2] * a * a) / RE
    inside = (r >= np.polyval(g["ln"], a)) & (r <= np.polyval(g["lf"], a))
    return psi, inside


def incidence(psi, rs, h=0.0):
    look = np.arctan2((RE + h) * np.sin(psi), rs - (RE + h) * np.cos(psi))
    return look + psi


def mask_lines(z, psi, rs):
    """z, psi: (azimuth, range) arrays, range increasing away from the sensor. Returns shadow, layover masks."""
    r1 = RE + z
    look = np.arctan2(r1 * np.sin(psi), rs - r1 * np.cos(psi))
    R = np.sqrt(rs ** 2 + r1 ** 2 - 2 * rs * r1 * np.cos(psi))
    cm = np.maximum.accumulate(look, 1)
    sh = np.zeros(z.shape, bool)
    sh[:, 1:] = look[:, 1:] <= cm[:, :-1]
    # only lit points can fold onto others
    Rl = np.where(sh, -np.inf, R)
    pm = np.maximum.accumulate(Rl, 1)
    Rl = np.where(sh, np.inf, R)
    fm = np.minimum.accumulate(Rl[:, ::-1], 1)[:, ::-1]
    lay = np.zeros(z.shape, bool)
    lay[:, 1:] |= R[:, 1:] <= pm[:, :-1]
    lay[:, :-1] |= R[:, :-1] >= fm[:, 1:]
    return sh, lay & ~sh


def terrain(z, cell):
    k = np.pad(z, 1, mode="edge").astype("float64")
    dzdx = ((k[:-2, 2:] + 2 * k[1:-1, 2:] + k[2:, 2:]) - (k[:-2, :-2] + 2 * k[1:-1, :-2] + k[2:, :-2])) / (8 * cell)
    dzdy = ((k[:-2, :-2] + 2 * k[:-2, 1:-1] + k[:-2, 2:]) - (k[2:, :-2] + 2 * k[2:, 1:-1] + k[2:, 2:])) / (8 * cell)
    return dzdx, dzdy


def run(g, z, T):
    """Masks and factors on the DEM grid. Returns dict of arrays."""
    H, W = z.shape
    cell = T.a
    x = T.c + (np.arange(W) + 0.5) * cell
    y = T.f - (np.arange(H) + 0.5) * cell
    X, Y = np.meshgrid(x, y)
    u = g["u"]
    v = np.array([-u[1], u[0]])
    psi, inside = psi_grid(g, X, Y)
    r, a = X * u[0] + Y * u[1], X * v[0] + Y * v[1]
    r0, a0 = r.min(), a.min()
    nr, na = int((r.max() - r0) / STEP) + 1, int((a.max() - a0) / STEP) + 1
    sh, lay = np.zeros((na, nr), bool), np.zeros((na, nr), bool)
    rr = r0 + np.arange(nr) * STEP
    for s in range(0, na, 400):
        aa = a0 + np.arange(s, min(s + 400, na)) * STEP
        RR, AA = np.meshgrid(rr, aa)
        xx, yy = RR * u[0] + AA * v[0], RR * u[1] + AA * v[1]
        c, rw = (xx - T.c) / cell - 0.5, (T.f - yy) / cell - 0.5
        zz = map_coordinates(z, [rw, c], order=1, mode="constant", cval=-1e4)
        out = zz < -5000
        # outside the DEM: use a low flat surface so it neither shades nor folds
        zz = np.where(out, 500.0, zz)
        ps, _ = psi_grid(g, xx, yy)
        ps = np.maximum(ps, 1e-4)
        q, l = mask_lines(zz, ps, g["Rs"])
        sh[s:s + 400], lay[s:s + 400] = q, l
    ir, ia = np.rint((r - r0) / STEP).astype(int).clip(0, nr - 1), np.rint((a - a0) / STEP).astype(int).clip(0, na - 1)
    dx, dy = terrain(z, cell)
    th = incidence(psi, g["Rs"], z)
    # unit vector ground -> sensor
    lx, ly, lz = -np.sin(th) * u[0], -np.sin(th) * u[1], np.cos(th)
    gm = np.hypot(dx, dy)
    n = np.sqrt(1 + gm ** 2)
    cosloc = (-dx * lx - dy * ly + lz) / n
    # downslope unit vector: horizontal along -grad, dropping
    with np.errstate(all="ignore"):
        dsx, dsy, dsz = -dx / gm / n, -dy / gm / n, -gm / n
    sens = dsx * lx + dsy * ly + dsz * lz
    slope_r = np.arctan(dx * u[0] + dy * u[1])   # positive: rises away from the sensor, i.e. faces it
    stretch = np.sin(th - slope_r)
    return dict(inside=inside, shadow=sh[ia, ir], layover=lay[ia, ir], inc=th, cosloc=cosloc, sens=sens, stretch=stretch)


def well(m, bar=0.3):
    img = m["inside"] & ~m["shadow"] & ~m["layover"]
    return img, img & (m["stretch"] >= 0.3) & (m["cosloc"] >= np.cos(np.radians(75))) & (np.abs(m["sens"]) >= bar)


if __name__ == "__main__":
    sx, sy = 355364, 3130032
    for k, g in geoms().items():
        psi, ins = psi_grid(g, np.array([sx]), np.array([sy]))
        print(k, "look az(UTM) %.1f" % (np.degrees(np.arctan2(*g["u"])) % 360), "H km %.0f" % ((g["Rs"] - RE) / 1e3),
              "fit/width %.0f m" % g["res"], "inc range %.1f-%.1f" % g["inc"],
              "| source inside", bool(ins[0]), "inc %.1f" % np.degrees(incidence(psi, g["Rs"], 4800.0)[0]))
