"""Figures 1 to 3: product timeline, the patch in context, and the equal-freedom comparison (values recomputed with the registered R03 functions)."""
import contextlib
import datetime as dt
import io
import json
import runpy

import geopandas as gpd
import matplotlib
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import lib  # noqa: E402

F = "./figures"
INK, INK2, GRID = "#191919", "#666666", "#dddddd"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titlelocation": "left"})
D = lambda s: dt.datetime.strptime(s, "%Y-%m-%d %H:%M")

# 1 timeline
P = [("098", "2026-06-20 12:20", "2026-07-02 12:20", "2026-08-12 05:00"), ("098", "2026-07-02 12:20", "2026-07-14 12:20", "2026-08-12 17:35"), ("098", "2026-07-14 12:20", "2026-07-26 12:20", "2026-08-13 13:52"),
     ("098", "2026-07-26 12:20", "2026-08-19 12:20", "2026-08-25 01:07"), ("048", "2026-06-29 00:00", "2026-07-11 00:00", "2026-08-12 23:22"), ("048", "2026-07-11 00:00", "2026-07-23 00:00", "2026-08-13 20:44"),
     ("048", "2026-07-23 00:00", "2026-08-16 00:00", "2026-08-21 22:26")]
fig, ax = plt.subplots(figsize=(9.5, 3.9))
for i, (t, a, b, p) in enumerate(P):
    c = BLUE if t == "098" else ORANGE
    ax.barh(i, (D(b) - D(a)).total_seconds() / 86400, left=D(a), height=0.42, color=c)
    ax.plot([D(b), D(p)], [i, i], color=GRID, lw=1, zorder=0)
    ax.plot(D(p), i, "o", ms=8, mfc=c, mec="white", mew=1.5)
ax.axvline(D("2026-08-26 02:52"), color=INK2, lw=1.5, ls=(0, (6, 4)))
ax.text(D("2026-08-26 12:00"), -0.75, "collapse\n26 Aug 02:52 UTC", fontsize=8, va="top", color=INK2)
ax.text(D("2026-08-13 13:52"), 1.6, "scar flagged once (18 cells, unwrapping not trusted)", fontsize=8, va="center", ha="right")
ax.set_yticks(range(len(P)), [f"{t}  {D(a):%d %b} to {D(b):%d %b}" for t, a, b, _ in P])
ax.set_ylim(6.6, -0.9)
ax.set_xlim(D("2026-06-17 00:00"), D("2026-09-03 00:00"))
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
ax.set_title("Every live NISAR pair over the scar came out in the last two weeks before the collapse")
ax.plot([], [], "s", color=BLUE, label="track 098, ascending: sees part of the scar")
ax.plot([], [], "s", color=ORANGE, label="track 048, descending: scar in layover")
ax.plot([], [], "o", color=INK2, label="dot: product public")
ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.1), ncol=3, frameon=False, fontsize=8)
plt.savefig(f"{F}/nisar_1_timeline.png", dpi=170, bbox_inches="tight")
plt.close()

with contextlib.redirect_stdout(io.StringIO()):
    A = runpy.run_path("./code/nisar/attack6.py")
SC, vis, rgi, near, x, y, K = (A[k] for k in ("SC", "vis", "rgi", "near", "x", "y", "K"))

# 3 equal freedom
allow = vis & ~rgi
M, r0, c0 = A["crop"](SC)
mp = A["maps"](allow)
_, cs, _ = A["controls"](M, r0, c0, allow)
k = (mp[1] >= 0.4) & (mp[2] >= 0.9) & ~rgi & ~near
bias = float(np.angle(np.exp(1j * mp[0][k]).mean()))
s0 = A["score"](M, r0, c0, allow, mp, bias)
S = [A["score"](M, r, c, allow, mp, bias) for r, c, _ in cs]
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.3), sharey=True)
for a, m, t in zip(ax, ("M1", "M3"), ("Most coherent piece of each slope", "Largest value found anywhere on each slope")):
    v = np.array([abs(s[m]) for s in S if s.get(m) is not None])
    a.hist(v, bins=np.arange(0, 92, 4), color=BLUE, rwidth=0.88)
    a.plot([abs(s0[m])] * 2, [0, 14], color=ORANGE, lw=2)
    a.plot(abs(s0[m]), 14, "o", ms=9, mfc=ORANGE, mec="white", mew=1.5)
    a.text(abs(s0[m]), 19, f"scar {abs(s0[m]):.0f} cm\nrank 1 of {len(v) + 1}", ha="center", fontsize=9)
    a.set_title(t)
    a.set_xlabel("size of range change, 26 Jul to 19 Aug (cm)")
    a.yaxis.grid(True, color=GRID, lw=0.8)
    a.set_axisbelow(True)
ax[0].set_ylabel("matched slopes that did not fail")
fig.suptitle("The scar still stands out when every slope is searched the same way", x=0.07, ha="left", fontsize=11)
plt.tight_layout(rect=(0, 0, 1, 0.97))
plt.savefig(f"{F}/nisar_3_equal_freedom.png", dpi=170)
plt.close()
json.dump(dict(scar={m: s0[m] for m in ("M1", "M2", "M3")}, controls=[{m: s.get(m) for m in ("M1", "M2", "M3", "usable_km2")} for s in S]), open(f"{lib.D}/r03_values.json", "w"))

# 2 patch in context
z = np.load(f"{lib.D}/s2_ice.npz")
B = (353400, 3128000, 357400, 3132000)
rgb = np.stack([z["20260812_red"], z["20260812_green"], z["20260812_blue"]], -1)
rgb = np.clip(rgb / np.percentile(rgb, 98), 0, 1) ** 0.7
g = gpd.read_file(lib.SRC).to_crs(32645)
sc = g[g.zone == "scar"]
ice = gpd.read_file(f"{lib.D}/rgi7_clip.geojson")
me = gpd.read_file(f"{lib.D}/ext_meena_zenodo_22730419/files/inventory/candidates_attributed.gpkg").to_crs(32645)
me = me[me.distance(sc.geometry.union_all()) == 0]
p = np.load(f"{lib.D}/patch_mask.npz")
mv = A["maps"](vis)
val = np.where((mv[1] >= 0.30) & (mv[2] >= 0.9), np.angle(np.exp(1j * (mv[0] - bias))) * K, np.nan)
div = LinearSegmentedColormap.from_list("d", ["#0f4a96", "#84b9f3", "#ececec", "#f8b08a", "#c2410c"])
fig, ax = plt.subplots(1, 2, figsize=(10, 5.2), sharey=True)
ax[0].imshow(rgb, extent=(B[0], B[2], B[1], B[3]))
im = ax[1].imshow(val, extent=(x[0] - 20, x[-1] + 20, y[-1] - 10, y[0] + 10), cmap=div, vmin=-80, vmax=80, interpolation="nearest")
ax[1].set_facecolor("white")
for a in ax:
    ice.boundary.plot(ax=a, color="#338ced", lw=1)
    sc.boundary.plot(ax=a, color="white", lw=3.4)
    sc.boundary.plot(ax=a, color=INK, lw=1.6)
    a.contour(p["x"], p["y"], p["patch"], [0.5], colors=["#00d9ae"], linewidths=1.8)
    me.boundary.plot(ax=a, color="#ee7fac", lw=1.8)
    a.set_xlim(354300, 356800)
    a.set_ylim(3128800, 3131200)
    a.set_xticks([354500, 355500, 356500], ["354.5", "355.5", "356.5"])
    a.set_xlabel("UTM 45N east (km)")
    a.set_ylabel("")
ax[0].set_yticks([3129000, 3130000, 3131000], ["3129", "3130", "3131"])
ax[0].set_ylabel("north (km)")
ax[0].set_title("Sentinel-2, 12 Aug 2026")
ax[1].set_title("Range change, 26 Jul to 19 Aug (white: no value)")
for c, t in ((INK, "scar"), ("#00d9ae", "coherent rock patch"), ("#338ced", "glacier outline (RGI 7)"), ("#ee7fac", "zone found by Meena (2026)")):
    ax[0].plot([], [], color=c, lw=2, label=t)
ax[0].legend(loc="lower left", fontsize=7.5, facecolor="white", framealpha=0.9)
cb = fig.colorbar(im, ax=ax, fraction=0.022, pad=0.02)
cb.set_label("cm, positive = away from radar")
cb.outline.set_visible(False)
fig.text(0.07, 0.0, "Contains modified Copernicus Sentinel data 2026. NISAR: NASA/ISRO. Zones: Meena 2026, doi 10.5281/zenodo.22730419, CC BY 4.0.", fontsize=7, color=INK2)
plt.savefig(f"{F}/nisar_2_patch.png", dpi=170, bbox_inches="tight")
