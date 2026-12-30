"""Resolve the 2-pi ambiguity: complex speckle offsets of the coherent scar patch against same-shaped stable control patches.

For each pair the shift (east, north) maximises the summed squared coherence of 60 m cells. Shift along the range direction converts to
line-of-sight change with the local slope. Controls give the empirical bias and noise."""
import glob
import json
import os

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from scipy.optimize import minimize

import lib

fs = {os.path.basename(f)[4:12]: f for f in sorted(glob.glob(f"{lib.D}/gslc/098_*.npz"))}
z = np.load(fs["20260714"])
x, y = z["x"], z["y"]
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
shp = (len(y), len(x))
scar = ~geometry_mask(g[g.zone == "scar"].geometry, shp, tr)
wide = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(150), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
hs = ndi.gaussian_filter(h, 6)
gy, gx = np.gradient(hs, 5)
gy = -gy
o = np.load(glob.glob(f"{lib.D}/gunw/098_20260714_20260726_X05026*.npz")[0])
r, c = np.argmin(abs(o["rg_y"] - lib.SY)), np.argmin(abs(o["rg_x"] - lib.SX))
lx, ly, inc = (float(o[k][0, r, c]) for k in ("rg_losUnitVectorX", "rg_losUnitVectorY", "rg_incidenceAngle"))
u = -np.array([lx, ly]) / np.hypot(lx, ly)  # horizontal unit vector pointing away from the sensor
th = np.radians(inc)
drop = -(gx * u[0] + gy * u[1])  # terrain fall per metre when moving away from the sensor
gain = np.sin(th) + drop * np.cos(th)  # LOS increase per metre of map shift away from the sensor
print(f"incidence {inc:.1f} deg, away-from-sensor direction east {u[0]:.2f} north {u[1]:.2f}, gain on scar {np.median(gain[scar]):.2f}")
S = {}


def load(d):
    if d not in S:
        S[d] = np.nan_to_num(np.load(fs[d])["HH"])
    return S[d]


def box(a, w=13):
    return ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w) if np.iscomplexobj(a) else ndi.uniform_filter(a, w)


def cohmap(a, b):
    return np.abs(box(a * np.conj(b))) / np.sqrt(box(np.abs(a) ** 2) * box(np.abs(b) ** 2) + 1e-20)


CELL = 12


def shift_est(a, b, mask):
    """Best (dx, dy) in metres of b relative to a inside mask. Positive dx: features moved east."""
    rr, cc = np.where(mask)
    r0, r1, c0, c1 = max(rr.min() - 16, 0), rr.max() + 17, max(cc.min() - 16, 0), cc.max() + 17
    A, B, M = a[r0:r1, c0:c1], b[r0:r1, c0:c1], mask[r0:r1, c0:c1]
    ny, nx = A.shape
    F = np.fft.fft2(B)
    fy, fx = np.fft.fftfreq(ny)[:, None], np.fft.fftfreq(nx)[None]
    ii, jj = np.mgrid[0:ny, 0:nx]
    cid = (ii // CELL) * (nx // CELL + 1) + jj // CELL
    cid = cid[M]
    AM = A[M]
    na = np.bincount(cid, np.abs(AM) ** 2)

    def q(d):
        Bs = np.fft.ifft2(F * np.exp(2j * np.pi * (fx * d[0] + fy * -d[1])))[M]
        k = AM * np.conj(Bs)
        s = np.bincount(cid, k.real) + 1j * np.bincount(cid, k.imag)
        nb = np.bincount(cid, np.abs(Bs) ** 2)
        ok = na > 0
        return -np.sum(np.abs(s[ok]) ** 2 / np.sqrt(na[ok] * nb[ok] + 1e-20)) / np.sum(np.sqrt(na[ok] * nb[ok]))

    best = min(((q((i, j)), i, j) for i in np.arange(-1.5, 1.6, 0.5) for j in np.arange(-1.5, 1.6, 0.5)))
    m = minimize(q, best[1:], method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-7, initial_simplex=[best[1:], (best[1] + .2, best[2]), (best[1], best[2] + .2)]))
    return m.x[0] * 5, m.x[1] * 5, np.sqrt(-m.fun)


base = cohmap(load("20260714"), load("20260726"))
patch = ndi.binary_opening((base > 0.4) & scar, iterations=2)
lab, n = ndi.label(ndi.binary_dilation(patch, iterations=4))
sz = ndi.sum(patch, lab, range(1, n + 1))
patch &= lab == np.argmax(sz) + 1
print("patch", patch.sum() * 25 / 1e6, "km2, elevation", np.percentile(h[patch], [5, 50, 95]).round(), "share inside RGI", rgi[patch].mean().round(2))
np.savez_compressed(f"{lib.D}/patch_mask.npz", patch=patch, x=x, y=y)
rr, cc = np.where(patch)
rng = np.random.default_rng(1)
P = [("20260608", "20260620"), ("20260620", "20260702"), ("20260702", "20260714"), ("20260714", "20260726"), ("20260726", "20260819")]
res = []
for d1, d2 in P:
    a, b = load(d1), load(d2)
    coh = cohmap(a, b)
    target = float(np.median(coh[patch]))
    ctl, tries = [], 0
    while len(ctl) < 60 and tries < 6000:
        tries += 1
        dr, dc = rng.integers(-560, 560, 2)
        R, C = rr + dr, cc + dc
        if R.min() < 20 or C.min() < 20 or R.max() >= shp[0] - 20 or C.max() >= shp[1] - 20:
            continue
        if wide[R, C].any() or rgi[R, C].mean() > 0.05:
            continue
        m = float(np.median(coh[R, C]))
        if m < 0.35 or abs(m - max(target, 0.4)) > 0.2 or np.median(gain[R, C]) < 0.7:
            continue
        k = np.zeros(shp, bool)
        k[R, C] = True
        e, no, qv = shift_est(a, b, k)
        gn = float(np.median(gain[R, C]))
        ctl.append((e, no, (e * u[0] + no * u[1]) * gn, qv, m, gn))
    ctl = np.array(ctl)
    e, no, qv = shift_est(a, b, patch)
    gn = float(np.median(gain[patch]))
    los = (e * u[0] + no * u[1]) * gn
    bias = np.median(ctl[:, 2])
    sd = 1.4826 * np.median(np.abs(ctl[:, 2] - bias))
    mv = [e - np.median(ctl[:, 0]), no - np.median(ctl[:, 1])]
    az = np.array([-u[1], u[0]])
    res.append(dict(d1=d1, d2=d2, patch_coh=target, los_cm=100 * (los - bias), sd_cm=100 * sd, sd_max=100 * np.abs(ctl[:, 2] - bias).max(),
                    n=len(ctl), east_cm=100 * mv[0], north_cm=100 * mv[1], ctl_coh=float(np.median(ctl[:, 4])),
                    rank=float((np.abs(ctl[:, 2] - bias) >= abs(los - bias)).mean())))
    print(d1, d2, {k: (round(float(v), 2) if not isinstance(v, str) else v) for k, v in res[-1].items() if k not in ("d1", "d2")}, flush=True)
json.dump(res, open(f"{lib.D}/speckle.json", "w"), indent=1)
