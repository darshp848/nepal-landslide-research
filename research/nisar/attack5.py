"""R01 V7: each band alone. Wrapped patch phase against same-shaped controls, then which whole-cycle counts fit both bands at once."""
import json

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi

import lib

C0 = 299792458.0
m = np.load(f"{lib.D}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
shp, tr = patch.shape, from_origin(m["x"][0] - 2.5, m["y"][0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
wide = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(200), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
out = {}
for d1, d2 in (("20260726", "20260819"), ("20260714", "20260726")):
    z1, z2 = (np.load(f"{lib.D}/r01/gslc_{d}_P05023_HH.npz") for d in (d1, d2))
    xb, yb = z1["xB"], z1["yB"]
    ci, ri = np.round((xb - x[0]) / 5).astype(int), np.round((y[0] - yb) / 5).astype(int)
    ok = (ci >= 4) & (ci < shp[1] - 4)
    on = lambda q: q[np.ix_(ri, ci[ok])]
    IA = np.nan_to_num(z1["A"]) * np.conj(np.nan_to_num(z2["A"]))
    IA8 = ndi.uniform_filter1d(IA.real, 8, axis=1) + 1j * ndi.uniform_filter1d(IA.imag, 8, axis=1)
    I = {"A": on(IA8), "B": np.nan_to_num(z1["B"])[:, ok] * np.conj(np.nan_to_num(z2["B"])[:, ok])}
    pB = on(ndi.uniform_filter1d(patch.astype("f4"), 8, axis=1)) > 0.5
    wB, rB = on(wide), on(rgi.astype("f4"))
    rr, cc = np.where(pB)
    r = {}
    for b in "AB":
        lam = C0 / float(z1["f" + b]) * 100
        s = I[b][rr, cc].sum()
        ctl = []
        for dr in range(-560, 561, 20):
            for dc in range(-66, 67, 3):
                R, C = rr + dr, cc + dc
                if R.min() < 0 or C.min() < 0 or R.max() >= pB.shape[0] or C.max() >= pB.shape[1] or wB[R, C].any() or rB[R, C].mean() > 0.15:
                    continue
                q = I[b][R, C]
                k = abs(q.sum()) / (np.abs(q).sum() + 1e-20)
                if k > 0.2:
                    ctl.append(np.angle(q.sum()))
        ctl = np.array(ctl)
        b0 = np.angle(np.exp(1j * ctl).mean())
        e = np.angle(np.exp(1j * (ctl - b0)))
        r[b] = (float(np.angle(np.exp(1j * (np.angle(s) - b0))) * lam / 4 / np.pi), float(1.4826 * np.median(np.abs(e)) * lam / 4 / np.pi), lam / 2, len(ctl))
        print(f"{d1}-{d2} band {b}: wrapped patch {r[b][0]:+.2f} +- {r[b][1]:.2f} cm, cycle {r[b][2]:.2f} cm, controls {len(ctl)}")
    fit = []
    for n in range(-9, 13):
        for k in range(-9, 13):
            a, b = r["A"][0] + n * r["A"][2], r["B"][0] + k * r["B"][2]
            fit.append(((a - b) / np.hypot(r["A"][1], r["B"][1]), n, k, 0.5 * (a + b)))
    fit = sorted((f for f in fit if abs(f[0]) < 2), key=lambda f: f[3])
    print("   whole-cycle pairs where the bands agree within 2 sd:", [f"{f[3]:+.0f} cm (n {f[1]}, m {f[2]}, {f[0]:+.1f} sd)" for f in fit])
    out[f"{d1}-{d2}"] = dict(bands=r, fits=[f[3] for f in fit])
json.dump(out, open(f"{lib.D}/r01_bands.json", "w"), indent=1)
