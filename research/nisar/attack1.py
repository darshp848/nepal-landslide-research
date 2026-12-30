"""R01 part 1: V1-V4 and patch amplitude. See data/nisar/rules/R01_range_attack.md."""
import glob
import json
import os

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi

import lib
import rule

D_ = lib.D
C0 = 299792458.0
out = {}
m = np.load(f"{D_}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
shp = patch.shape
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
sg = g[g.zone.isin(["scar", "path"])].geometry
wide = ~geometry_mask(sg.buffer(200), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{D_}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
hs = ndi.gaussian_filter(h, 6)
gy, gx = np.gradient(hs, 5)
gy = -gy
T = rule.terrain("098", lib.pairs("098")[0]["file"])
u = -np.array([np.nanmean(T["lx"]), np.nanmean(T["ly"])])
u /= np.hypot(*u)
th = np.radians(39.1)
gain = np.sin(th) - (gx * u[0] + gy * u[1]) * np.cos(th)
X, Y = np.meshgrid(x, y)


def bx(a, w):
    return (ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w)) if np.iscomplexobj(a) else ndi.uniform_filter(a, w)


def get(d, src):
    """src: 'X' reprocessed HH, 'P' provisional HH, 'V' reprocessed HV."""
    if src == "X":
        a, b = np.load(f"{D_}/gslc/098_{d}_X05026.npz")["HH"], np.load(f"{D_}/gslcb/098_{d}.npz")
        return np.nan_to_num(a), np.nan_to_num(b["HH"]), b["x"], b["y"], float(b["fA"]), float(b["fB"])
    z = np.load(f"{D_}/r01/gslc_{d}_{'P05023_HH' if src == 'P' else 'X05026_HV'}.npz")
    return np.nan_to_num(z["A"]), np.nan_to_num(z["B"]), z["xB"], z["yB"], float(z["fA"]), float(z["fB"])


def measure(d1, d2, src="X", win=13, mask=None, sel=None):
    a1, b1, xb, yb, fA, fB = get(d1, src)
    a2, b2, *_ = get(d2, src)
    K = C0 / (4 * np.pi * (fB - fA)) * 100
    mask = patch if mask is None else mask
    IA = a1 * np.conj(a2)
    J = bx(IA, win)
    cohA = np.abs(bx(IA, 13)) / np.sqrt(bx(np.abs(a1) ** 2, 13) * bx(np.abs(a2) ** 2, 13) + 1e-20)
    ci = np.round((xb - x[0]) / 5).astype(int)
    ri = np.round((y[0] - yb) / 5).astype(int)
    ok = (ci >= 4) & (ci < shp[1] - 4)

    def on_b(q):
        return q[np.ix_(ri, ci[ok])]

    pa = on_b(J)
    D = b1[:, ok] * np.conj(b2[:, ok]) * np.conj(pa / (np.abs(pa) + 1e-20))
    pB = on_b(ndi.uniform_filter1d(mask.astype("f4"), 8, axis=1)) > 0.5
    ca, wB, rB, hB, gB, XB, YB = (on_b(q) for q in (cohA, wide, rgi.astype("f4"), h, gain, X, Y))
    rr, cc = np.where(pB)
    s = D[pB].sum()
    tgt = float(np.median(ca[pB]))
    ctl = []
    # fixed lattice of same-shaped controls, every 100 m north by 120 m east
    for dr in range(-560, 561, 20):
        for dc in range(-66, 67, 3):
            R, C = rr + dr, cc + dc
            if R.min() < 0 or C.min() < 0 or R.max() >= D.shape[0] or C.max() >= D.shape[1]:
                continue
            if wB[R, C].any() or rB[R, C].mean() > 0.15:
                continue
            q = float(np.median(ca[R, C]))
            if abs(q - tgt) > 0.12:
                continue
            ctl.append((np.angle(D[R, C].sum()), hB[R, C].mean(), gB[R, C].mean(), XB[R, C].mean(), YB[R, C].mean()))
    ctl = np.array(ctl)
    k = np.ones(len(ctl), bool) if sel is None else sel(ctl, hB[pB].mean(), gB[pB].mean())
    if k.sum() < 12:
        return dict(n=int(k.sum()))
    c = ctl[k, 0]
    bias = np.angle(np.exp(1j * c).mean())
    dv = np.angle(np.exp(1j * (c - bias))) * K
    return dict(cm=float(np.angle(np.exp(1j * (np.angle(s) - bias))) * K), sd=float(1.4826 * np.median(np.abs(dv - np.median(dv)))),
                max_ctl=float(np.abs(dv).max()), n=int(k.sum()), cohA=tgt,
                cohB=float(np.abs(s) / np.sqrt((np.abs(b1[:, ok][pB]) ** 2).sum() * (np.abs(b2[:, ok][pB]) ** 2).sum())))


V = {"base (X05026 HH, 65 m)": {}, "looks 35 m": dict(win=7), "looks 125 m": dict(win=25),
     "patch eroded 10 m": dict(mask=ndi.binary_erosion(patch, iterations=2)), "patch dilated 20 m": dict(mask=ndi.binary_dilation(patch, iterations=4)),
     "ref north": dict(sel=lambda c, hh, gg: c[:, 4] > lib.SY), "ref south": dict(sel=lambda c, hh, gg: c[:, 4] < lib.SY),
     "ref east": dict(sel=lambda c, hh, gg: c[:, 3] > lib.SX), "ref west": dict(sel=lambda c, hh, gg: c[:, 3] < lib.SX),
     "ref same elevation": dict(sel=lambda c, hh, gg: abs(c[:, 1] - hh) < 250), "ref same gain": dict(sel=lambda c, hh, gg: abs(c[:, 2] - gg) < 0.2),
     "HV": dict(src="V"), "P05023 HH (available live)": dict(src="P")}
print(f"patch: elevation {h[patch].mean():.0f} m, gain {gain[patch].mean():.2f}, area {patch.sum() * 25e-6:.4f} km2")
for n, k in V.items():
    try:
        out[n] = r = measure("20260726", "20260819", **k)
        print(f"{n:28s}", {q: round(v, 2) for q, v in r.items()}, flush=True)
    except FileNotFoundError as e:
        print(n, "missing input", os.path.basename(str(e.filename)))
for src, nm in (("X", "HH"), ("V", "HV"), ("P", "P05023")):
    for d1, d2 in (("20260714", "20260726"), ("20260714", "20260819")):
        try:
            out[f"{nm} {d1}-{d2}"] = r = measure(d1, d2, src=src)
            print(f"{nm} {d1}-{d2}", {q: round(v, 2) for q, v in r.items()}, flush=True)
        except FileNotFoundError as e:
            print(nm, d1, d2, "missing", os.path.basename(str(e.filename)))
json.dump(out, open(f"{D_}/r01_variants.json", "w"), indent=1)

print("\namplitude (dB) of the patch relative to off-glacier ground at the same elevation +-250 m outside the scar")
ref = ~wide & ~rgi & (abs(h - h[patch].mean()) < 250) & (gain > 0.7)
for f in sorted(glob.glob(f"{D_}/gslc/098_*.npz")):
    d = os.path.basename(f)[4:12]
    if d < "20260601":
        continue
    a = np.abs(np.nan_to_num(np.load(f)["HH"])) ** 2
    s = f"  {d} HH {10 * np.log10(a[patch].mean() / a[ref].mean()):+.2f}"
    fv = f"{D_}/r01/gslc_{d}_X05026_HV.npz"
    if os.path.exists(fv):
        v = np.abs(np.nan_to_num(np.load(fv)["A"])) ** 2
        s += f"  HV {10 * np.log10(v[patch].mean() / v[ref].mean()):+.2f}"
    print(s)
