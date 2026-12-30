"""Phase history of the scar from our own GSLC interferograms (track 098), rock and ice separately.

Reference: coherent ground 300-1800 m from the scar, outside glaciers and outside the avalanche path, plane + height removed."""
import glob
import json
import os
import sys

import geopandas as gpd
import matplotlib
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import lib  # noqa: E402

fs = sorted(glob.glob(f"{lib.D}/gslc/098_*.npz"))
fs = [f for f in fs if os.path.basename(f)[4:12] <= "20260831"]
z0 = np.load(fs[0])
x, y = z0["x"], z0["y"]
dx = float(x[1] - x[0])
dy = float(y[0] - y[1])
print("GSLC grid", x.shape, y.shape, dx, dy, z0["pols"], "lambda", float(z0["wavelength"]))
tr = from_origin(x[0] - dx / 2, y[0] + dy / 2, dx, dy)
g = gpd.read_file(lib.SRC).to_crs(32645)
inside = lambda zone, buf=0: ~geometry_mask([g[g.zone == zone].geometry.iloc[0].buffer(buf)], (len(y), len(x)), tr)
scar, path = inside("scar"), inside("path")
near, far = inside("scar", 300), inside("scar", 1800)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, (len(y), len(x)), tr)
X, Y = np.meshgrid(x, y)
s2 = np.load(f"{lib.ROOT}/data/s2_prepost.npz")
P, b = s2["pre"], s2["bounds"]
ndsi = (P[1] - P[4]) / (P[1] + P[4] + 1)
rc = [(b[3] - Y) / 10 - 0.5, (X - b[0]) / 10 - 0.5]
ice = ndi.map_coordinates(ndi.median_filter(ndsi, 3), rc, order=1, mode="nearest") > 0.4
h, _, _ = lib.dem_on(x, y)
lam = float(z0["wavelength"]) * 100

W = (int(round(60 / dy)) | 1, int(round(60 / dx)) | 1)  # 60 m looks
box = lambda a: ndi.uniform_filter(a.real, W) + 1j * ndi.uniform_filter(a.imag, W) if np.iscomplexobj(a) else ndi.uniform_filter(a, W)
S = {}
for f in fs:
    s = np.load(f)["HH"]
    S[os.path.basename(f)[4:12]] = np.nan_to_num(s)
days = sorted(S)
pairs = [(a, c) for a, c in zip(days[:-1], days[1:])]
out, maps = [], {}
for a, c in pairs:
    I = S[a] * np.conj(S[c])
    J = box(I)
    p1, p2 = box(np.abs(S[a]) ** 2), box(np.abs(S[c]) ** 2)
    coh = np.abs(J) / np.sqrt(p1 * p2 + 1e-20)
    ref = far & ~near & ~path & ~rgi & (coh > 0.5)
    # complex-domain reference fit: iterate plane + height on the residual angle
    u = np.stack([np.ones(ref.sum()), (X[ref] - lib.SX) / 2e3, (Y[ref] - lib.SY) / 2e3, (h[ref] - 4800) / 1e3], 1)
    v = J[ref] / np.abs(J[ref])
    co = np.array([np.angle(v.mean()), 0, 0, 0.0])
    for _ in range(8):
        r = np.angle(v * np.exp(-1j * (u @ co)))
        k = np.abs(r) < 1.5
        d, *_ = np.linalg.lstsq(u[k][::7], r[k][::7], rcond=None)
        co = co + d
    res = 1.4826 * np.median(np.abs(r - np.median(r)))
    model = co[0] + co[1] * (X - lib.SX) / 2e3 + co[2] * (Y - lib.SY) / 2e3 + co[3] * (h - 4800) / 1e3
    Jr = J * np.exp(-1j * model)
    maps[a, c] = (np.angle(Jr).astype("f4"), coh.astype("f4"))
    row = dict(d1=a, d2=c, dt=int((np.datetime64(f"{c[:4]}-{c[4:6]}-{c[6:]}") - np.datetime64(f"{a[:4]}-{a[4:6]}-{a[6:]}")).astype(int)),
               ref_n=int(ref.sum()), ref_scatter_cm=res * lam / 4 / np.pi, height_coef=co[3])
    for nm, q in (("rock", scar & ~ice), ("ice", scar & ice), ("path", path & ~ice)):
        row[f"{nm}_coh_med"] = float(np.median(coh[q]))
        row[f"{nm}_share_coh40"] = float((coh[q] > 0.4).mean())
        m = q & (coh > 0.4)
        n = m.sum()
        if n * dx * dy > 5000:
            w = Jr[m] / np.abs(Jr[m])
            row[f"{nm}_km2"] = n * dx * dy / 1e6
            row[f"{nm}_phase"] = float(np.angle(w.mean()))
            row[f"{nm}_R"] = float(np.abs(w.mean()))
            row[f"{nm}_cm_wrapped"] = row[f"{nm}_phase"] * lam / 4 / np.pi
    out.append(row)
    print(a, c, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items() if k not in ("d1", "d2")}, flush=True)
json.dump(out, open(f"{lib.D}/patch_series.json", "w"), indent=1, default=float)
print("scar ice/snow share (S2 17 Nov 2025):", round(float(ice[scar].mean()), 2))

show = [p for p in pairs if p[0] >= (sys.argv[1] if len(sys.argv) > 1 else "20260527")]
fig, ax = plt.subplots(2, len(show), figsize=(5.2 * len(show), 10), squeeze=False)
sg = g[g.zone.isin(["scar", "path"])]
for j, p in enumerate(show):
    ph, c = maps[p]
    e = [x[0], x[-1], y[-1], y[0]]
    al = np.clip((c - 0.2) / 0.3, 0, 1)
    ax[0, j].set_facecolor("0.6")
    im = ax[0, j].imshow(ph, cmap="twilight_shifted", vmin=-np.pi, vmax=np.pi, extent=e, alpha=al, interpolation="nearest")
    ax[1, j].imshow(c, cmap="gray", vmin=0, vmax=1, extent=e)
    for k in (0, 1):
        sg.boundary.plot(ax=ax[k, j], color="lime", lw=1.4)
        ax[k, j].contour(X[::4, ::4], Y[::4, ::4], ice[::4, ::4], [0.5], colors="deepskyblue", linewidths=0.6)
        ax[k, j].set_xlim(lib.SX - 1000, lib.SX + 1000)
        ax[k, j].set_ylim(lib.SY - 1000, lib.SY + 1000)
        ax[k, j].tick_params(labelsize=6)
    ax[0, j].set_title(f"{p[0]}-{p[1]} phase (rad), 60 m looks", fontsize=9)
plt.colorbar(im, ax=ax[0, -1], shrink=0.8)
plt.tight_layout()
plt.savefig(f"{lib.D}/patch_maps.png", dpi=70)
