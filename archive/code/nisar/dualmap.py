"""Maps of two-band range change (about 200 m windows) and single-band phase, to look for artefacts around the scar."""
import glob
import os
import sys

import geopandas as gpd
import matplotlib
import numpy as np
from scipy import ndimage as ndi

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import lib  # noqa: E402

A_ = {os.path.basename(f)[4:12]: f for f in sorted(glob.glob(f"{lib.D}/gslc/098_*.npz"))}
B_ = {os.path.basename(f)[4:12]: f for f in glob.glob(f"{lib.D}/gslcb/098_*.npz")}
P = [tuple(a.split("-")) for a in sys.argv[1].split(",")]
g = gpd.read_file(lib.SRC).to_crs(32645)
sg = g[g.zone.isin(["scar", "path"])]
rgi = gpd.read_file(f"{lib.D}/rgi7_clip.geojson")
bx = lambda a, w: ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w)
fig, ax = plt.subplots(2, len(P), figsize=(5.4 * len(P), 10), squeeze=False)
for j, (d1, d2) in enumerate(P):
    za, zb = np.load(A_[d1]), np.load(B_[d1])
    x, y, xb, yb = za["x"], za["y"], zb["x"], zb["y"]
    K = 299792458.0 / (4 * np.pi * (float(zb["fB"]) - float(zb["fA"]))) * 100
    a1, a2 = np.nan_to_num(za["HH"]), np.nan_to_num(np.load(A_[d2])["HH"])
    I = a1 * np.conj(a2)
    J = bx(I, 13)
    ci = np.clip(np.round((xb - x[0]) / 5).astype(int), 0, len(x) - 1)
    pa = J[:, ci]
    pa = pa / (np.abs(pa) + 1e-20)
    b1, b2 = np.nan_to_num(zb["HH"]), np.nan_to_num(np.load(B_[d2])["HH"])
    D = b1 * np.conj(b2) * np.conj(pa)
    w = (41, 5)  # 205 m x 200 m
    S = bx(D, w)
    n1, n2 = ndi.uniform_filter(np.abs(b1) ** 2, w), ndi.uniform_filter(np.abs(b2) ** 2, w)
    c = np.abs(S) / np.sqrt(n1 * n2 + 1e-20)
    q = c > 0.5
    bias = np.angle((S[q] / np.abs(S[q])).mean())
    R = np.angle(S * np.exp(-1j * bias)) * K
    e = [xb[0], xb[-1], yb[-1], yb[0]]
    ax[0, j].set_facecolor("0.6")
    k = ax[0, j].imshow(R, cmap="RdBu_r", vmin=-60, vmax=60, extent=e, alpha=np.clip((c - 0.2) / 0.25, 0, 1), interpolation="nearest", aspect="equal")
    ax[0, j].set_title(f"{d1}-{d2} two-band range change, cm\nscatter where coherence > 0.5: {1.48 * np.median(np.abs(R[q])):.1f} cm", fontsize=9)
    ax[1, j].imshow(c, cmap="gray", vmin=0, vmax=1, extent=e)
    for i in (0, 1):
        sg.boundary.plot(ax=ax[i, j], color="lime", lw=1.5)
        rgi.boundary.plot(ax=ax[i, j], color="deepskyblue", lw=0.5)
        ax[i, j].set_xlim(lib.SX - 2400, lib.SX + 2400)
        ax[i, j].set_ylim(lib.SY - 2400, lib.SY + 2400)
        ax[i, j].tick_params(labelsize=6)
    plt.colorbar(k, ax=ax[0, j], shrink=0.7)
plt.tight_layout()
plt.savefig(f"{lib.D}/dualmap.png", dpi=65)
