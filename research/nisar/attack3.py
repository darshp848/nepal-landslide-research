"""R01 part 3 (V5): range and azimuth offset of the patch from band-A RSLC speckle, orbit geometry removed, against same-shaped controls.

Every 5 m map cell is projected into each radar image with that image's own geolocation cube. The secondary image is resampled onto the
reference pixel lattice of the patch with an integer shift; the remaining sub-pixel offset is found by maximising local coherence."""
import json

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import minimize
from pyproj import Transformer

import lib

LL = Transformer.from_crs(32645, 4326, always_xy=True)
m = np.load(f"{lib.D}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
shp = patch.shape
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
wide = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(200), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
X, Y = np.meshgrid(x, y)
GEOID = -33.0  # ellipsoid minus EGM2008 near 28.3 N 85.5 E, metres (constant; it cancels between patch and controls)


class Rs:
    def __init__(s, d):
        z = np.load(f"{lib.D}/r01/rslc_{d}_P05023_HH.npz")
        s.S, s.az, s.rg = np.nan_to_num(z["HH"]), z["az"], z["rg"]
        s.dt, s.dr = s.az[1] - s.az[0], s.rg[1] - s.rg[0]
        t0, r0 = z["gt"].mean(), z["gr"].mean()
        s.t0, s.r0 = t0, r0
        # polynomial az, rg = f(lon, lat, h) fitted to the cube around the site
        H, Tm, R = np.meshgrid(z["gh"], z["gt"], z["gr"], indexing="ij")
        lo, la = (z["lon"] - 85.5255) * 50, (z["lat"] - 28.2885) * 50
        k = (abs(lo) < 4) & (abs(la) < 4)
        s.V = lambda a, b, c: np.stack([a ** i * b ** j * c ** l for i in range(4) for j in range(4) for l in range(4) if i + j + l <= 4], -1)
        A = s.V(lo[k], la[k], (H[k] - 4800) / 1000)
        s.ct, *_ = np.linalg.lstsq(A, Tm[k] - t0, rcond=None)
        s.cr, *_ = np.linalg.lstsq(A, R[k] - r0, rcond=None)
        s.err = (np.abs(A @ s.ct - Tm[k] + t0).max() / s.dt, np.abs(A @ s.cr - R[k] + r0).max())

    def rc(s, lon, lat, hh):
        A = s.V((lon - 85.5255) * 50, (lat - 28.2885) * 50, (hh - 4800) / 1000)
        return (A @ s.ct + s.t0 - s.az[0]) / s.dt, (A @ s.cr + s.r0 - s.rg[0]) / s.dr


lon, lat = LL.transform(X, Y)
hh = h + GEOID


def window(a, b, mask):
    """Reference and secondary chips covering the mask in radar geometry, plus the predicted mean offset (lines, samples)."""
    l1, p1 = a.rc(lon[mask], lat[mask], hh[mask])
    l2, p2 = b.rc(lon[mask], lat[mask], hh[mask])
    i0, i1, j0, j1 = int(l1.min()) - 8, int(l1.max()) + 9, int(p1.min()) - 8, int(p1.max()) + 9
    dl, dp = l2 - l1, p2 - p1
    ol, op = int(np.round(dl.mean())), int(np.round(dp.mean()))
    if min(i0, j0, i0 + ol, j0 + op) < 0 or max(i1, i1 + ol) >= a.S.shape[0] or max(j1, j1 + op) >= a.S.shape[1]:
        return None
    A, B = a.S[i0:i1, j0:j1], b.S[i0 + ol:i1 + ol, j0 + op:j1 + op]
    W = np.zeros(A.shape)
    np.add.at(W, (np.round(l1).astype(int) - i0, np.round(p1).astype(int) - j0), 1.0)
    # residual geometric offset per pixel (small), averaged with the same weights
    return A, B, W > 0, dl.mean() - ol, dp.mean() - op, dp.std() * a.dr, (l1.mean(), p1.mean())


def offset(A, B, M, start=(0.0, 0.0), cell=(10, 10)):
    ny, nx = A.shape
    F = np.fft.fft2(B)
    # centre the spectrum on its own peak so interpolation does not wrap (Doppler centroid)
    fy, fx = np.fft.fftfreq(ny)[:, None], np.fft.fftfreq(nx)[None]
    pw = np.abs(np.fft.fft(B, axis=0)) ** 2
    fc = np.angle((pw.mean(1) * np.exp(2j * np.pi * np.fft.fftfreq(ny))).sum()) / 2 / np.pi
    fy = (fy - fc + 0.5) % 1 - 0.5 + fc
    ii, jj = np.mgrid[0:ny, 0:nx]
    cid = ((ii // cell[0]) * (nx // cell[1] + 1) + jj // cell[1])[M]
    AM = A[M]
    na = np.bincount(cid, np.abs(AM) ** 2)

    def q(d):
        Bs = np.fft.ifft2(F * np.exp(2j * np.pi * (fy * d[0] + fx * d[1])))[M]
        k = AM * np.conj(Bs)
        s = np.bincount(cid, k.real) + 1j * np.bincount(cid, k.imag)
        nb = np.bincount(cid, np.abs(Bs) ** 2)
        w = np.sqrt(na * nb + 1e-20)
        return -np.sum(np.abs(s) ** 2 / w) / w.sum()

    gr = [(q((i, j)), i, j) for i in np.arange(-1.2, 1.21, 0.4) for j in np.arange(-1.2, 1.21, 0.4)]
    b = min(gr)
    r = minimize(q, b[1:], method="Nelder-Mead", options=dict(xatol=2e-4, fatol=1e-8, initial_simplex=[b[1:], (b[1] + .15, b[2]), (b[1], b[2] + .15)]))
    return r.x, np.sqrt(-r.fun)


res = {}
rr, cc = np.where(patch)
I = {d: Rs(d) for d in ("20260702", "20260714", "20260726", "20260819")}
for d, r in I.items():
    print(d, f"geometry fit error {r.err[0]:.4f} lines, {r.err[1] * 100:.2f} cm; spacing {r.dt * 6900:.2f} m x {r.dr:.3f} m")
for d1, d2 in (("20260726", "20260819"), ("20260714", "20260726"), ("20260702", "20260714"), ("20260714", "20260819")):
    a, b = I[d1], I[d2]

    def one(mask):
        w = window(a, b, mask)
        if w is None:
            return None
        A, B, M, gl, gp, sp, c = w
        (ol, op), coh = offset(A, B, M)
        return (op - gp) * a.dr * 100, (ol - gl) * a.dt * 6900 * 100, coh, h[mask].mean()

    s = one(patch)
    ctl = []
    for dr in range(-560, 561, 40):
        for dc in range(-560, 561, 48):
            R, C = rr + dr, cc + dc
            if R.min() < 0 or C.min() < 0 or R.max() >= shp[0] or C.max() >= shp[1] or wide[R, C].any() or rgi[R, C].mean() > 0.15:
                continue
            k = np.zeros(shp, bool)
            k[R, C] = True
            v = one(k)
            if v is not None and v[2] > 0.8 * s[2] and v[2] < 0.95:
                ctl.append(v)
    ctl = np.array(ctl)
    out = {}
    for i, nm in ((0, "range"), (1, "azimuth")):
        # controls corrected for a linear height trend, which absorbs small baseline or timing errors
        A = np.stack([np.ones(len(ctl)), (ctl[:, 3] - 4800) / 1000], 1)
        c = np.linalg.lstsq(A, ctl[:, i], rcond=None)[0]
        e = ctl[:, i] - A @ c
        for _ in range(3):
            k = np.abs(e) < 3 * 1.4826 * np.median(np.abs(e)) + 1e-6
            c = np.linalg.lstsq(A[k], ctl[k, i], rcond=None)[0]
            e = ctl[:, i] - A @ c
        v = s[i] - c[0] - c[1] * (s[3] - 4800) / 1000
        sd = 1.4826 * np.median(np.abs(e))
        out[nm] = dict(cm=float(v), sd=float(sd), max_ctl=float(np.abs(e).max()), n=len(ctl), n_ge=int((np.abs(e) >= abs(v)).sum()))
        print(f"{d1}-{d2} RSLC speckle {nm:8s} patch {v:+7.1f} cm, control sd {sd:.1f}, largest control {np.abs(e).max():.1f}, n {len(ctl)}, controls >= patch {out[nm]['n_ge']}; score patch {s[2]:.2f} controls {np.median(ctl[:, 2]):.2f}", flush=True)
    res[f"{d1}-{d2}"] = out
json.dump(res, open(f"{lib.D}/r01_rslc.json", "w"), indent=1)
