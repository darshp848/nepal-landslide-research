"""Maps of range offsets around the source for a list of T19 pairs. Usage: 16_fig_offsets.py out.png PAIR [PAIR ...]"""
import importlib
import sys

import geopandas as gpd
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import rule  # noqa: E402
from s1 import R  # noqa: E402

S = importlib.import_module("15_offset_scan")
T = rule.terrain()
out, pairs = sys.argv[1], sys.argv[2:]
g = gpd.read_file(R / "data/source.geojson").to_crs(32645)
rgi = gpd.read_file(R / "data/nisar/rgi7_clip.geojson").to_crs(32645)
hw = 3000
x0, y0 = rule.SRC
i0, i1 = int((rule.N - y0 - hw) // 80), int((rule.N - y0 + hw) // 80)
j0, j1 = int((x0 - hw - rule.W) // 80), int((x0 + hw - rule.W) // 80)
ext = [(rule.W + j0 * 80 - x0) / 1e3, (rule.W + j1 * 80 - x0) / 1e3, (rule.N - i1 * 80 - y0) / 1e3, (rule.N - i0 * 80 - y0) / 1e3]
n = len(pairs)
nc = min(n, 3)
nr = -(-n // nc)
fig, ax = plt.subplots(nr, nc, figsize=(3.3 * nc + 1.2, 3.7 * nr), squeeze=False, sharex=True, sharey=True, layout="constrained")
gy, gx = np.gradient(T["h"], -80, 80)
hs = (1 + (-gx * -0.6 - gy * 0.6)) / np.sqrt(1 + gx**2 + gy**2)
for a, p in zip(ax.ravel(), pairs):
    f = R / "data/s1slc/offmap" / f"{p}.npz"
    rg, _, _ = S.clean(f)
    a.imshow(hs[i0:i1, j0:j1], extent=ext, cmap="gray", vmin=-.3, vmax=1.6, alpha=.6)
    yy, xx = np.where(np.isfinite(rg[i0:i1, j0:j1]))
    v = rg[i0:i1, j0:j1][yy, xx]
    im = a.scatter(ext[0] + (xx + .5) * .08, ext[3] - (yy + .5) * .08, c=v * 100, s=9, marker="s", cmap="RdBu_r", vmin=-60, vmax=60, linewidths=0)
    for q, col, lw in ((rgi, "#2a9d8f", .7), (g, "k", 1.6)):
        b = q.copy()
        b["geometry"] = q.geometry.translate(-x0, -y0).scale(1e-3, 1e-3, origin=(0, 0))
        b.boundary.plot(ax=a, color=col, lw=lw)
    a.set_xlim(ext[0], ext[1])
    a.set_ylim(ext[2], ext[3])
    d = p.split("_")
    M = dict(zip(("05", "06", "07", "08", "09"), ("May", "Jun", "Jul", "Aug", "Sep")))
    a.set_title(f"{int(d[1][6:])} {M[d[1][4:6]]} to {int(d[2][6:])} {M[d[2][4:6]]} {d[2][:4]}\n{rule.days(p)} days, track {int(d[0][1:])}", fontsize=9)
    a.set_aspect("equal")
for a in ax.ravel()[n:]:
    a.axis("off")
for a in ax[-1]:
    a.set_xlabel("km east of source centre", fontsize=8)
for a in ax[:, 0]:
    a.set_ylabel("km north", fontsize=8)
fig.colorbar(im, ax=ax, shrink=.7, label="Range offset, cm (red = away from satellite, downslope here)")
yrs = sorted({p.split("_")[2][:4] for p in pairs})
fig.supxlabel("Black: scar outline. Green: RGI 7.0 glaciers. Blank: no reliable match, shadow or gentle ground.\n"
              f"Contains modified Copernicus Sentinel data [{', '.join(yrs)}].", fontsize=7, x=.01, ha="left")
fig.savefig(R / "figures" / out, dpi=150, bbox_inches="tight")
print("saved", out)
