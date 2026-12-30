"""Absolute range change of the scar patch from the phase difference between NISAR bands A (1239 MHz) and B (1293.5 MHz).

Synthetic wavelength c / 54.5 MHz = 5.5 m, so there is no cycle ambiguity below 2.7 m of LOS motion. Control patches of the same shape on
stable ground give bias and noise. The single-band phase then supplies the fine value once the cycle number n is fixed."""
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

A_ = {os.path.basename(f)[4:12]: f for f in sorted(glob.glob(f"{lib.D}/gslc/098_*.npz"))}
B_ = {os.path.basename(f)[4:12]: f for f in glob.glob(f"{lib.D}/gslcb/098_*.npz")}
m = np.load(f"{lib.D}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
shp = patch.shape
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
wide = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(200), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
X, Y = np.meshgrid(x, y)
zb = np.load(B_["20260714"])
xb, yb, fA, fB = zb["x"], zb["y"], float(zb["fA"]), float(zb["fB"])
KSYN = 299792458.0 / (4 * np.pi * (fB - fA)) * 100  # cm per rad
KA = 299792458.0 / (4 * np.pi * fA) * 100
CYC = 2 * np.pi * KA
print(f"synthetic wavelength {299792458 / (fB - fA):.2f} m, {KSYN:.1f} cm/rad; band A cycle {CYC:.2f} cm; B grid {xb[0]}, {yb[0]} vs A {x[0]}, {y[0]}")
ci = np.round((xb - x[0]) / 5).astype(int)  # A column at each B sample
ri = np.round((y[0] - yb) / 5).astype(int)
good = (ci >= 4) & (ci < shp[1] - 4)
bx = lambda a, w: ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w)
mean8 = lambda a: ndi.uniform_filter1d(a.astype("f4"), 8, axis=1)
onB = lambda a: a[np.ix_(ri, ci[good])]
pB = onB(mean8(patch)) > 0.5
half = onB(X) + 0 * pB
parts = {"patch": pB}
arc = pB & (onB(X) > 355640)
parts["arc (east)"] = arc
parts["interior (west)"] = pB & ~arc
hB, wB, rB = onB(h), onB(wide.astype("f4")) > 0, onB(rgi.astype("f4")) > 0


def run(d1, d2):
    a1, a2 = (np.nan_to_num(np.load(A_[d])["HH"]) for d in (d1, d2))
    IA = a1 * np.conj(a2)
    JA = bx(IA, 13)
    cohA = np.abs(JA) / np.sqrt(ndi.uniform_filter(np.abs(a1) ** 2, 13) * ndi.uniform_filter(np.abs(a2) ** 2, 13) + 1e-20)
    pa = onB(JA)
    pa = pa / (np.abs(pa) + 1e-20)
    b1, b2 = (np.nan_to_num(np.load(B_[d])["HH"])[:, good] for d in (d1, d2))
    IB = b1 * np.conj(b2)
    D = IB * np.conj(pa)
    ca = onB(cohA)
    P1, P2 = np.abs(b1) ** 2, np.abs(b2) ** 2
    out = {}
    for nm, mk in parts.items():
        rr, cc = np.where(mk)
        tgt = float(np.median(ca[mk]))
        s = D[mk].sum()
        cb = np.abs(s) / np.sqrt(P1[mk].sum() * P2[mk].sum())
        rng, ctl, t = np.random.default_rng(3), [], 0
        while len(ctl) < 400 and t < 40000:
            t += 1
            R, C = rr + rng.integers(-560, 560), cc + rng.integers(-70, 70)
            if R.min() < 0 or C.min() < 0 or R.max() >= D.shape[0] or C.max() >= D.shape[1] or wB[R, C].any() or rB[R, C].mean() > .15:
                continue
            q = float(np.median(ca[R, C]))
            if abs(q - tgt) > 0.12:
                continue
            k = D[R, C].sum()
            ctl.append((np.angle(k), np.abs(k) / np.sqrt(P1[R, C].sum() * P2[R, C].sum()), hB[R, C].mean()))
        if len(ctl) < 30:
            out[nm] = dict(n_ctl=len(ctl), coh=tgt)
            continue
        ctl = np.array(ctl)
        bias = np.angle(np.exp(1j * ctl[:, 0]).mean())
        dv = np.angle(np.exp(1j * (ctl[:, 0] - bias)))
        sd = 1.4826 * np.median(np.abs(dv))
        # Cramer-Rao style noise from the band-B coherence, for comparison
        N = len(rr) * 200 / (3.75 * 8 / 1.22 * 7)
        th = np.sqrt((1 - cb ** 2) / (2 * N * cb ** 2))
        los = float(np.angle(np.exp(1j * (np.angle(s) - bias))) * KSYN)
        out[nm] = dict(los_cm=los, sd_cm=float(sd * KSYN), theory_cm=float(th * KSYN), rms_cm=float(dv.std() * KSYN), cohA=tgt, cohB=float(cb), n_ctl=len(ctl),
                       p=float((np.abs(dv) * KSYN >= abs(los)).mean()))
    return out


P = [tuple(a.split("-")) for a in sys.argv[1:]] or [
    ("20260115", "20260127"), ("20260208", "20260220"), ("20260608", "20260620"), ("20260620", "20260702"), ("20260702", "20260714"),
    ("20260714", "20260726"), ("20260726", "20260819"), ("20260620", "20260714"), ("20260702", "20260726"), ("20260714", "20260819"), ("20260702", "20260819")]
R = {}
for d1, d2 in P:
    R[f"{d1}-{d2}"] = r = run(d1, d2)
    for nm, v in r.items():
        print(d1, d2, f"{nm:16s}", {k: round(q, 2) for k, q in v.items()}, flush=True)
json.dump(R, open(f"{lib.D}/dualband.json", "w"), indent=1)
