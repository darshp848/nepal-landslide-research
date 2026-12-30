"""Phase history of the coherent scar patch in every consecutive pair, with the same statistic on same-shaped control patches.

The patch mask was drawn on the 14-26 Jul pair; here it is fixed for all other pairs. Phases are relative to a robust plane + height fit
of coherent off-glacier ground 300-1800 m away. Values are wrapped: true motion = value + n x 12.1 cm."""
import glob
import json
import os
import sys

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi

import lib

mode = sys.argv[1] if len(sys.argv) > 1 else "consecutive"
fs = {os.path.basename(f)[4:12]: f for f in sorted(glob.glob(f"{lib.D}/gslc/098_*.npz"))}
m = np.load(f"{lib.D}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
shp = patch.shape
g = gpd.read_file(lib.SRC).to_crs(32645)
sg = g[g.zone.isin(["scar", "path"])].geometry
wide, far = ~geometry_mask(sg.buffer(300), shp, tr), ~geometry_mask(sg.buffer(1800), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
X, Y = np.meshgrid(x, y)
rr, cc = np.where(patch)
days = [d for d in sorted(fs) if d <= "20260831"]
if mode == "consecutive":
    P = list(zip(days[:-1], days[1:]))
else:
    P = [tuple(a.split("-")) for a in sys.argv[2:]]
S, out = {}, []


def load(d):
    if d not in S:
        if len(S) > 2:
            S.pop(min(S))
        S[d] = np.nan_to_num(np.load(fs[d])["HH"])
    return S[d]


bx = lambda a: ndi.uniform_filter(a, 13)
CM = 24.196324 / 4 / np.pi
for a, b in P:
    A, B = load(a), load(b)
    I = A * np.conj(B)
    J = bx(I.real) + 1j * bx(I.imag)
    coh = np.abs(J) / np.sqrt(bx(np.abs(A) ** 2) * bx(np.abs(B) ** 2) + 1e-20)
    ref = far & ~wide & ~rgi & (coh > 0.45)
    dt = int((np.datetime64(f"{b[:4]}-{b[4:6]}-{b[6:]}") - np.datetime64(f"{a[:4]}-{a[4:6]}-{a[6:]}")).astype(int))
    row = dict(d1=a, d2=b, dt=dt, ref_km2=ref.sum() * 25e-6, patch_coh=float(np.median(coh[patch])))
    if ref.sum() > 20000:
        U = lambda q: np.stack([np.ones(len(X[q])), (X[q] - lib.SX) / 2e3, (Y[q] - lib.SY) / 2e3, (h[q] - 4800) / 1e3], 1)
        u, v = U(ref), J[ref] / np.abs(J[ref])
        # start from the best of several height slopes so a steep atmosphere gradient does not trap the fit
        best = max(((np.abs((v * np.exp(-1j * k * u[:, 3])).mean()), k) for k in np.arange(-4, 4.1, 0.25)))
        co = np.array([np.angle((v * np.exp(-1j * best[1] * u[:, 3])).mean()), 0, 0, best[1]])
        for _ in range(10):
            r = np.angle(v * np.exp(-1j * (u @ co)))
            k = np.abs(r) < 1.5
            co = co + np.linalg.lstsq(u[k][::7], r[k][::7], rcond=None)[0]
        Jr = I * np.exp(-1j * (U(np.ones(shp, bool)) @ co).reshape(shp))
        rng = np.random.default_rng(2)
        ctl, t = [], 0
        while len(ctl) < 300 and t < 20000:
            t += 1
            R, C = rr + rng.integers(-560, 560), cc + rng.integers(-560, 560)
            if R.min() < 0 or C.min() < 0 or R.max() >= shp[0] or C.max() >= shp[1]:
                continue
            if wide[R, C].any() or rgi[R, C].mean() > 0.15 or np.median(coh[R, C]) < 0.3:
                continue
            s = Jr[R, C].sum()
            ctl.append(np.angle(s))
        ctl = np.array(ctl)
        s = Jr[patch].sum()
        ph = float(np.angle(s))
        sd = float(1.4826 * np.median(np.abs(ctl - np.median(ctl))))
        full = float(np.abs(s) / np.sqrt((np.abs(A[patch]) ** 2).sum() * (np.abs(B[patch]) ** 2).sum()))
        row.update(phase=ph, cm=ph * CM, sd_cm=sd * CM, p95_cm=float(np.percentile(np.abs(ctl), 95) * CM), n_ctl=len(ctl),
                   patch_coh_full=full, looks=int(patch.sum()), p_ctl=float((np.abs(ctl) >= abs(ph)).mean()), height_slope=float(co[3]))
    out.append(row)
    print({k: (round(float(v), 2) if not isinstance(v, (str, int)) else v) for k, v in row.items()}, flush=True)
json.dump(out, open(f"{lib.D}/patch_history_{mode}.json", "w"), indent=1, default=float)
