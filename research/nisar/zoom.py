"""Close-up of the source for each track-098 pair: 20 m wrapped phase, 20 m coherence, 80 m anomaly and flagged clusters."""
import sys

import geopandas as gpd
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import lib  # noqa: E402
import rule  # noqa: E402

trk, half, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
sel = sys.argv[4].split(",") if len(sys.argv) > 4 else None
pp = [p for p in lib.pairs(trk) if (sel is None or p["d1"] in sel)]
best = {}
for p in pp:
    best[p["d1"], p["d2"]] = p  # sorted by name: X05026 replaces P05023
pp = sorted(best.values(), key=lambda p: p["d1"])
scar = gpd.read_file(lib.SRC).to_crs(32645)
scar = scar[scar.zone.isin(["scar", "path"])]
rgi = gpd.read_file(f"{lib.D}/rgi7_clip.geojson")
fig, ax = plt.subplots(len(pp), 4, figsize=(19, 4.7 * len(pp)), squeeze=False)
for i, p in enumerate(pp):
    o = lib.load(p, wrapped=True)
    T = rule.terrain(trk, p["file"])
    a, ok, _ = rule.anomaly(o, T)
    thr = max(2.0, 4 * 1.4826 * np.nanmedian(np.abs(a[ok & ~T["rgi"]])))
    cl, lab = rule.clusters(a, T, thr)
    x, y = o["x20"], o["y20"]
    e2, e8 = [x[0], x[-1], y[-1], y[0]], [o["x80"][0], o["x80"][-1], o["y80"][-1], o["y80"][0]]
    ph = np.where(o["wrapped_i2"] == -32768, np.nan, o["wrapped_i2"] / 1e4)
    c = o["coh20_u1"] / 250.0
    ims = [(ph, "twilight", -np.pi, np.pi, e2, "wrapped phase 20 m (rad)"), (c, "gray", 0, 1, e2, "coherence 20 m"),
           (np.where(np.isfinite(o["unwrappedPhase"]), o["unwrappedPhase"], np.nan) * float(o["wavelength"]) * 100 / 4 / np.pi, "RdBu_r", None, None, e8, "unwrapped, cm LOS (pair)"),
           (a, "RdBu_r", -6, 6, e8, "anomaly, cm/12 d")]
    for j, (im, cm, v0, v1, e, ttl) in enumerate(ims):
        if v0 is None:
            X, Y = np.meshgrid(o["x80"], o["y80"])
            q = (abs(X - lib.SX) < half) & (abs(Y - lib.SY) < half) & np.isfinite(im)
            m = np.median(im[q])
            v0, v1 = m - 12, m + 12
        k = ax[i, j].imshow(im, cmap=cm, vmin=v0, vmax=v1, extent=e, interpolation="nearest")
        plt.colorbar(k, ax=ax[i, j], shrink=0.8)
        scar.boundary.plot(ax=ax[i, j], color="lime", lw=1.3)
        rgi.boundary.plot(ax=ax[i, j], color="deepskyblue", lw=0.5)
        if j == 3:
            ax[i, j].contour(o["x80"], o["y80"], lab > 0, [0.5], colors="k", linewidths=1.2)
        ax[i, j].set_xlim(lib.SX - half, lib.SX + half)
        ax[i, j].set_ylim(lib.SY - half, lib.SY + half)
        ax[i, j].set_title(f"{p['d1']}-{p['d2']} {p['crid']} {ttl}", fontsize=8)
        ax[i, j].tick_params(labelsize=6)
plt.tight_layout()
plt.savefig(out, dpi=75)
