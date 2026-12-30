"""Figures 1, 2, 4 and 5. Figure 3 is drawn by fig3() after validate_geometry.py has run."""
import glob
import os
import sys

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import BoundaryNorm, ListedColormap, LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

D = os.environ.get("RADAR_DATA", "./data/")
OUT = os.environ.get("RADAR_OUT", "../")
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8, "legend.frameon": False,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "savefig.dpi": 170, "savefig.bbox": "tight", "savefig.pad_inches": 0.08})
S1C = "Contains modified Copernicus Sentinel data"
SEEN = ["#B2182B", "#F4A582", "#2166AC"]
CL = {1: ("shadow", "#222222"), 2: ("layover", "#E08214"), 3: ("imaged but poor", "#CFCFCF"), 4: ("well seen", "#2B8CBE")}


def outlines():
    a = gpd.read_file(D + "source.geojson").to_crs(32645)
    b = gpd.read_file(D + "source_refined.geojson").to_crs(32645)
    return a, b[b.zone == "scar"], b[b.zone == "path"]


def fig1():
    with rasterio.open(OUT + "well_seen_counts_cog.tif") as s:
        c, T = s.read(), s.transform
    V = pd.read_csv(OUT + "visibility_by_aspect.csv")
    fig = plt.figure(figsize=(10, 9.2), layout="constrained")
    g = fig.add_gridspec(3, 3, height_ratios=[1.25, 1, 1])
    ax = fig.add_subplot(g[0, :])
    k = c[2][::4, ::4].astype(float)
    k[k == 255] = np.nan
    t = np.load(D + "terrain_box.npz")["z"][::4, ::4]
    ext = (255, 455, 3080, 3180)
    ax.imshow(LightSource(315, 45).hillshade(t, vert_exag=1, dx=120, dy=120), cmap="gray", extent=ext, alpha=.35, vmin=0, vmax=1)
    ax.imshow(np.minimum(k, 2), cmap=ListedColormap(SEEN), norm=BoundaryNorm([-.5, .5, 1.5, 2.5], 3), extent=ext, interpolation="nearest")
    ax.plot(355.36, 3130.03, "o", ms=11, mfc="none", mec="k", mew=1.8)
    ax.annotate("failed slope", (355.36, 3130.03), (330, 3112), arrowprops=dict(arrowstyle="-", lw=.8), bbox=dict(fc="w", ec="none", pad=1.5))
    ax.set(xlabel="Easting, UTM 45N (km)", ylabel="Northing (km)", title="a  Steep high ground seen well by 0, 1 or 2+ of all Sentinel-1 and NISAR passes")
    ax.ticklabel_format(useOffset=False, style="plain")
    A = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    q = V[V.area.str.startswith("200")]
    L = "bcdefg"
    for r, bar in enumerate(("0.3", "0.5")):
        for j, sat in enumerate(("Sentinel-1", "NISAR", "Sentinel-1 + NISAR")):
            a = fig.add_subplot(g[r + 1, j])
            w = q[(q.satellites == sat) & q.test.str.contains(">= " + bar)].set_index("region").loc[A]
            b = np.zeros(8)
            for col, cc in zip(("pct_0", "pct_1", "pct_2plus"), SEEN):
                a.bar(A, w[col], bottom=b, color=cc, width=.82, edgecolor="w", lw=.5)
                b += w[col].values
            for x, v in enumerate(w.pct_0):
                a.text(x, v + 1.5 if v < 12 else v - 6.5, f"{v:.0f}", ha="center", color="k" if v < 12 else "w", fontsize=8)
            a.set_ylim(0, 100)
            a.set_title(f"{L[r * 3 + j]}  {sat}, sensitivity ≥ {bar}")
            if j == 0:
                a.set_ylabel("Share of steep ground (%)")
            if r == 1:
                a.set_xlabel("Direction the slope faces")
    fig.legend(handles=[Patch(fc=c_, label=l) for c_, l in zip(SEEN, ("seen well by none (number = %)", "by one", "by two or more"))], loc="outside lower center", ncols=3)
    fig.savefig(OUT + "fig1_blind_spots.png")
    plt.close(fig)


def fig2():
    a, b, _ = outlines()
    with rasterio.open(OUT + "visibility_class_cog.tif") as s:
        w = rasterio.windows.from_bounds(353400, 3128500, 357400, 3131500, s.transform).round_offsets().round_lengths()
        c, n, T = s.read(window=w), list(s.descriptions), s.window_transform(w)
    with rasterio.open(D + "visibility_class.tif") as s:
        nn = list(s.descriptions)
        w = rasterio.windows.from_bounds(353400, 3128500, 357400, 3131500, s.transform).round_offsets().round_lengths()
        c = s.read(window=w)
    ex = np.array([T.c, T.c + c.shape[2] * 30, T.f - c.shape[1] * 30, T.f]) / 1e3
    V = pd.read_csv(OUT + "visibility_by_track.csv")
    V = V[V.region == "failed slope (first pass outline)"].set_index("track")
    tr = [("S1_85A", "Sentinel-1 85A, looks east"), ("S1_19D", "Sentinel-1 19D, looks west"), ("S1_121D", "Sentinel-1 121D, looks west"), ("NI_48D", "NISAR 48D, looks east"), ("NI_98A", "NISAR 98A, looks west")]
    fig, ax = plt.subplots(2, 3, figsize=(10, 6), layout="constrained", sharex=True, sharey=True)
    for i, (k, t) in enumerate(tr):
        x = ax.flat[i]
        m = np.minimum(c[nn.index(k)], 4)
        x.imshow(m, cmap=ListedColormap([CL[j][1] for j in (1, 2, 3, 4)]), norm=BoundaryNorm([.5, 1.5, 2.5, 3.5, 4.5], 4), extent=ex, interpolation="nearest")
        for g_, st in ((a, "-"), (b, "--")):
            for p in g_.geometry.explode():
                xx, yy = np.array(p.exterior.coords.xy) / 1e3
                x.plot(xx, yy, color="#D6006C", lw=1.6 if st == "-" else 1, ls=st)
        r = V.loc[k]
        x.set_title(f"{'abcde'[i]}  {t}\nshadow {r.shadow:.0f} %, layover {r.layover:.0f} %, well seen {r.well_seen_03:.0f} %")
        x.ticklabel_format(useOffset=False, style="plain")
    ax[1, 2].axis("off")
    ax[1, 2].legend(handles=[Patch(fc=v[1], label=v[0]) for v in CL.values()] + [Line2D([], [], color="#D6006C", lw=1.6, label="failed slope, first outline"), Line2D([], [], color="#D6006C", lw=1, ls="--", label="failed slope, refined scar")],
                    loc="center", title="Percentages are inside the first outline", fontsize=9)
    for x in ax[1, :2]:
        x.set_xlabel("Easting (km)")
    ax[0, 2].tick_params(labelbottom=True)
    ax[0, 2].set_xlabel("Easting (km)")
    for x in ax[:, 0]:
        x.set_ylabel("Northing (km)")
    fig.text(.995, -.025, "Elevation: Copernicus DEM GLO-30", ha="right", fontsize=7, color="#555555")
    fig.savefig(OUT + "fig2_failed_slope_views.png")
    plt.close(fig)


def fig3():
    import validate_geometry as V
    R = pd.read_csv(OUT + "geometry_validation.csv").set_index("track")
    S = pd.read_csv(OUT + "geometry_validation_shift.csv")
    f = D + "val_" + R.loc["S1_19D", "scene"] + ".npy"
    g = np.load(f)
    c = V.classes("S1_19D")
    sl = np.s_[1900:3100, 1700:3300]
    ex = np.array([331000 + 17000, 331000 + 33000, 3154000 - 31000, 3154000 - 19000]) / 1e3
    fig, ax = plt.subplots(2, 2, figsize=(10, 7.4), layout="constrained")
    ax[0, 0].imshow(10 * np.log10(np.maximum(g[sl], 1e-4)), cmap="gray", vmin=-20, vmax=4, extent=ex)
    ax[0, 0].set_title(f"a  Sentinel-1 RTC, orbit 19D, {R.loc['S1_19D', 'scene'][17:25]}, VV")
    ax[0, 1].imshow(np.minimum(c[sl], 4), cmap=ListedColormap([CL[j][1] for j in (1, 2, 3, 4)]), norm=BoundaryNorm([.5, 1.5, 2.5, 3.5, 4.5], 4), extent=ex, interpolation="nearest")
    ax[0, 1].set_title("b  Predicted from the elevation model alone")
    ax[0, 1].legend(handles=[Patch(fc=v[1], label=v[0]) for v in CL.values()], ncols=4, loc="upper center", bbox_to_anchor=(.5, -.16), columnspacing=1, handlelength=1.2)
    for x in ax[0]:
        x.set_xlabel("Easting (km)")
        x.ticklabel_format(useOffset=False, style="plain")
    ax[0, 0].set_ylabel("Northing (km)")
    for x, k, t in ((ax[1, 0], "layover_bal_acc", "c  Layover: agreement peaks with no shift"), (ax[1, 1], "shadow_bal_acc", "d  Shadow: agreement peaks 60 m east of place")):
        for (tr, mk), col in zip((("S1_19D", "o"), ("S1_121D", "s"), ("S1_85A", "^")), ("#2166AC", "#E08214", "#444444")):
            q = S[(S.track == tr) & (S.axis == "east")]
            x.plot(q.shift_m, 100 * q[k], marker=mk, ms=3.5, lw=1.2, color=col, label=tr[3:])
        x.axvline(0, color="k", lw=.6, ls=":")
        x.set(xlabel="Prediction slid east by (m)", ylabel="Balanced accuracy (%)", title=t)
    ax[1, 0].legend(title="Orbit")
    fig.text(.995, 1.012, S1C + " 2017, 2026", ha="right", fontsize=7, color="#555555")
    fig.savefig(OUT + "fig3_geometry_check.png")
    plt.close(fig)


def fig4():
    import backscatter as B
    out, frac = pd.read_pickle(D + "series.pkl")
    R = pd.read_csv(OUT + "backscatter_tests.csv").set_index(["orbit", "pol"])
    fig, ax = plt.subplots(2, 3, figsize=(10, 6.4), layout="constrained", sharex=True)
    for j, o in enumerate(("19D", "121D", "85A")):
        for i, p in enumerate(("vv", "vh")):
            x = ax[i, j]
            df = out[(o, p)]
            use = [0] + [k for k in df.columns[1:] if np.isfinite(df[k]).mean() > .9 and frac[o][k] >= .2 * 491]
            a = B.anomalies(B.residuals(df[use]), pd.Timestamp("2026-06-01"), pd.Timestamp("2026-10-31"))
            c = a[a.columns[1:]]
            x.fill_between(a.index, c.quantile(.00415, axis=1), c.quantile(.99585, axis=1), color="#E3E3E3", lw=0)
            x.fill_between(a.index, c.quantile(.025, axis=1), c.quantile(.975, axis=1), color="#BDBDBD", lw=0)
            pre = a.index < B.FAIL
            x.plot(a.index[pre], a[0][pre], "o-", color="#2166AC", ms=4, lw=1.3)
            x.plot(a.index[~pre], a[0][~pre], "s--", color="#B2182B", ms=4, lw=1.1, mfc="w")
            x.axvline(B.FAIL, color="k", lw=.8)
            x.axhline(0, color="k", lw=.4)
            r = R.loc[(o, p.upper())]
            x.set_title(f"{'abcdef'[i * 3 + j]}  {o} {p.upper()}: July-August {r.S1:+.2f} dB, p = {r.p_S1:.2f}")
            x.set_ylim((-8.5, 4.5) if p == "vv" else (-5, 5))
            x.xaxis.set_major_locator(matplotlib.dates.MonthLocator())
            x.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
        ax[1, j].set_xlabel("2026")
    ax[0, 2].text(.03, .05, "98 % of the slope is in\nlayover: 6 usable pixels", transform=ax[0, 2].transAxes, fontsize=8)
    for x in ax[:, 0]:
        x.set_ylabel("Change from normal (dB)")
    fig.legend(handles=[Line2D([], [], color="#2166AC", marker="o", ms=4, label="failed slope before the collapse"), Line2D([], [], color="#B2182B", marker="s", mfc="w", ls="--", ms=4, label="after it"), Line2D([], [], color="k", lw=.8, label="collapse, 26 Aug"),
                        Patch(fc="#BDBDBD", label="middle 95 % of control slopes"), Patch(fc="#E3E3E3", label="middle 99.17 %")], loc="outside lower center", ncols=5)
    fig.text(.995, 1.012, S1C + " 2016-2026", ha="right", fontsize=7, color="#555555")
    fig.savefig(OUT + "fig4_backscatter.png")
    plt.close(fig)


def fig5():
    import umbra_ortho as U
    o = np.load(D + "umbra_ortho_0901.npy")
    im = np.log(o + 100)
    _, b, p = outlines()
    k = gpd.read_file(OUT + "umbra_scar_and_cracks.geojson").to_crs(32645)
    fig, ax = plt.subplots(1, 2, figsize=(10, 5.4), layout="constrained")
    ex = np.array([U.OUT[0], U.OUT[2], U.OUT[1], U.OUT[3]]) / 1e3
    for x in ax:
        x.imshow(im, cmap="gray", vmin=np.percentile(im, 2), vmax=np.percentile(im, 99.5), extent=ex)
        for g_, col in ((b, "#FF5DA8"), (p, "#5CC8FF")):
            for q in g_.geometry.explode():
                xx, yy = np.array(q.exterior.coords.xy) / 1e3
                x.plot(xx, yy, color=col, lw=1.2)
        x.ticklabel_format(useOffset=False, style="plain")
        x.set_xlabel("Easting (km)")
    ax[0].set(ylabel="Northing (km)", title="a  Scar and scoured bench, 1 September 2026")
    ax[1].set(xlim=(355.55, 356.45), ylim=(3129.7, 3130.65), title="b  Ground behind the crown")
    h = np.array(k[k.zone == "radar headwall top"].geometry.iloc[0].coords) / 1e3
    ax[1].plot(h[:, 0], h[:, 1], color="#FFD92F", lw=1.6)
    for z, col, lw in (("line in crown belt", "#FF7F00", 1.8), ("other line", "#A6D854", 1)):
        for q in k[k.zone == z].geometry:
            xx, yy = np.array(q.coords.xy) / 1e3
            ax[1].plot(xx, yy, color=col, lw=lw)
    fig.legend(handles=[Line2D([], [], color=c, lw=2, label=l) for c, l in (("#FF5DA8", "scar outline (optical)"), ("#5CC8FF", "path outline (optical)"), ("#D9B400", "headwall top (radar)"), ("#FF7F00", "cracks parallel to the crown"), ("#7DB030", "other crack-like lines"))], loc="outside lower center", ncols=5)
    fig.text(.995, 1.012, "Umbra open data, CC BY 4.0", ha="right", fontsize=7, color="#555555")
    fig.savefig(OUT + "fig5_umbra_scar.png")
    plt.close(fig)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        globals()[n]()
