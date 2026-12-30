"""The two maps and the optical contact sheet. Usage: python figures.py [catalogue folder]"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from matplotlib.colors import LightSource, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

import build as B

try:
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = check_figure = panel_letter = lambda *a, **k: None

F = sys.argv[1] if len(sys.argv) > 1 else "../"
which = sys.argv[2:] or ["known", "unseen", "optical"]
K = B.K
X0, Y0, X1, Y1 = B.U.BOX
u = pd.read_csv(F + "units.csv", low_memory=False)
z = np.load(B.D + "terrain_box.npz")["z"].astype(float)
L = np.load(K + "units.npz")
lab = L["lab"]
assert list(L["names"]) == list(u.unit_id)
shade = LightSource(315, 45).hillshade(z, vert_exag=1.2, dx=30, dy=30)
ext = ((X0 - X0) / 1e3, (X1 - X0) / 1e3, 0, (Y1 - Y0) / 1e3)
km = lambda x, y: ((np.asarray(x) - X0) / 1e3, (np.asarray(y) - Y0) / 1e3)
sx, sy = km(*B.SCAR_XY)
ST = ["not_yet_examined", "no_motion_above_limit", "not_observable", "moving"]
NAME = {"moving": "Moving", "no_motion_above_limit": "No motion above a stated limit", "not_observable": "Not observable well by any pass", "not_yet_examined": "Visible, not yet examined*"}
COL = {"not_yet_examined": "#F2D7A0", "no_motion_above_limit": "#5FA8D3", "not_observable": "#2B1B4D", "moving": "#E4431B"}
CREDIT = "Contains modified Copernicus Sentinel data 2014-2026 (LiCSAR by COMET). Elevation: Copernicus DEM, © DLR, © Airbus."
TOWNS = {"Gyirong": (85.2975, 28.3950), "Syabrubesi": (85.3420, 28.1630), "Nyalam": (85.9820, 28.1560)}


def base(a, lim=None):
    a.imshow(shade, cmap="gray", vmin=-.3, vmax=1.15, extent=ext, interpolation="antialiased", zorder=0)
    a.set_aspect("equal")
    a.set_xlim(*(lim[:2] if lim else ext[:2]))
    a.set_ylim(*(lim[2:] if lim else ext[2:]))


def paint(a, v, cols, alpha=.88):
    """v: a small integer per unit, 0 = leave blank."""
    m = np.r_[0, v][lab]
    a.imshow(np.ma.masked_equal(m, 0), cmap=ListedColormap(cols), vmin=.5, vmax=len(cols) + .5, extent=ext, interpolation="nearest", alpha=alpha, zorder=1)


def scar(a, dx, dy, txt="Slope that failed\n26 Aug 2026"):
    a.annotate(txt, (sx, sy), (sx + dx, sy + dy), fontsize=7, ha="center", va="center", zorder=6, bbox=dict(fc="white", ec="none", alpha=.85, pad=1.2), arrowprops=dict(arrowstyle="-", color="black", lw=.9, shrinkB=3))
    a.plot(sx, sy, "o", mfc="none", mec="black", ms=7, mew=1.3, zorder=6)


def foot(a, handles, labels, text, ncols=2):
    """Legend and credits in a row of their own under the maps."""
    a.axis("off")
    a.legend(handles, labels, loc="upper center", ncols=ncols, borderaxespad=0, columnspacing=1.5)
    a.text(.5, 0, text, ha="center", va="bottom", fontsize=7, color="#555555", transform=a.transAxes)


def known():
    # Shows: Known and unknown: two maps, distance east and north, units by status (moving, no motion above a limit, not observable, not yet examined). 9,395 of 11,401 units are not yet examined, 322 of them searched but not measurable.
    # Methods: map_a_known_unknown.png
    # 1. Steep ground above 3500 m was divided into half-basin slope units from the Copernicus elevation model.
    # 2. A unit is not observable when no Sentinel-1 or NISAR pass sees half of it well.
    # 3. Moving means a NISAR zone or an InSAR cluster above the rule stated by its source.
    # 4. No motion above a limit is given only where the 2015-2025 InSAR search could measure at least half of the unit.
    # 5. Triangles mark moving units, which are too small to see at this scale.
    apply_figure_style()
    f, (a, b, k_) = plt.subplots(3, 1, figsize=(7.1, 9.3), height_ratios=[1, 1.5, .28], layout="constrained")
    v = u.status.map({k: i + 1 for i, k in enumerate(ST)}).to_numpy()
    cols = [COL[k] for k in ST]
    mv = u[u.status == "moving"]
    mx, my = km(mv.easting_m, mv.northing_m)
    h = B.HALF_INSAR / 1e3
    lim = (sx - h - 1, sx + h + 1, sy - h - 1, sy + h + 1)
    for ax, l in ((a, None), (b, lim)):
        base(ax, l)
        paint(ax, v, cols)
        ax.set_xlabel("Distance east (km)")
        ax.set_ylabel("Distance north (km)")
        ax.add_patch(Rectangle((sx - h, sy - h), 2 * h, 2 * h, fill=False, ec="black", lw=1.1, ls=(0, (4, 2)), zorder=5))
    a.plot(mx, my, "^", color=COL["moving"], mec="black", mew=.4, ms=4, zorder=5)
    q = (mx > lim[0]) & (mx < lim[1]) & (my > lim[2]) & (my < lim[3])
    b.plot(mx[q], my[q], "^", color=COL["moving"], mec="black", mew=.5, ms=5.5, zorder=5)
    a.set_title("Most high slopes are visible to open radar but have no motion search on record")
    b.set_title("Only the dashed 40 x 40 km part has been searched for slow motion")
    scar(b, 7.5, 8.5)
    n = u.status.value_counts()
    ar = u.groupby("status").area_km2.sum() / u.area_km2.sum() * 100
    hd = [Line2D([], [], marker="^", color=COL["moving"], mec="black", mew=.5, ls="", ms=6) if k == "moving" else Patch(fc=COL[k]) for k in ("moving", "no_motion_above_limit", "not_observable", "not_yet_examined")]
    foot(k_, hd, [f"{NAME[k]}: {n[k]:,} units, {ar[k]:.0f} % of ground" for k in ("moving", "no_motion_above_limit", "not_observable", "not_yet_examined")], f"* {int((u.status_reason.str.startswith('searched') & (u.status == 'not_yet_examined')).sum())} of these were searched with InSAR but could not be measured; the rest have no search on record.\nKnown and unknown, not a hazard map. Grey: ground outside the units.\n" + CREDIT + "\nNISAR zones: Meena 2026, CC BY 4.0.")
    panel_letter(a, "a", dx=-.07)
    panel_letter(b, "b", dx=-.07)
    f.savefig(F + "map_a_known_unknown.png", dpi=200)
    check_figure(f, F + "map_a_known_unknown.png", final_width_in=7.2, min_pt=7)
    plt.close(f)


def unseen():
    # Shows: Unseen units above people: map, distance east and north, units no open radar pass sees well, with and without settlement within 10 km downstream. 286 units have one.
    # Methods: map_b_unseen_above_people.png
    # 1. Units that no Sentinel-1 or NISAR pass sees well were taken from the catalogue.
    # 2. Water was routed downhill from the lowest point of each unit on the 30 m elevation model.
    # 3. A unit lies above people when that path passes mapped settlement within 10 km: five or more buildings close together, or a named place.
    # 4. Buildings and places come from Overture Maps, mostly OpenStreetMap, and are less complete in China.
    apply_figure_style()
    f, (a, k_) = plt.subplots(2, 1, figsize=(7.1, 5.0), height_ratios=[1, .2], layout="constrained")
    base(a)
    bl = u.status == "not_observable"
    p = u.people_within_10km_downstream == "yes"
    paint(a, np.where(bl & p, 2, np.where(bl, 1, 0)), ["#8FB3CC", "#B5179E"], 1)
    fl = B.U.flow()
    _, mark, _, settled, _, _ = B.exposure_layers(fl)
    w = B.U.window(fl["T"], fl["shape"])
    r, c = np.nonzero(settled[w])
    a.plot(c * .03 + .015, ext[3] - r * .03 - .015, ",", color="#7A5200", alpha=.35, zorder=2)
    H = fl["shape"]
    riv = ndi.binary_dilation(fl["acc"].reshape(H)[w] * 9e-4 >= 100, iterations=4)
    a.imshow(np.ma.masked_equal(riv.astype(int), 0), cmap=ListedColormap(["#1D4E89"]), extent=ext, interpolation="nearest", zorder=2)
    g = u[bl & p]
    x, y = km(g.easting_m, g.northing_m)
    a.plot(x, y, "o", mfc="none", mec="#B5179E", mew=.7, ms=5, zorder=4)
    for n, (lo, la) in TOWNS.items():
        tx, ty = km(*B.UT.transform(lo, la))
        a.plot(tx, ty, "s", color="black", ms=3, zorder=6)
        a.annotate(n, (tx, ty), (4, -8), textcoords="offset points", fontsize=7, zorder=6, bbox=dict(fc="white", ec="none", alpha=.8, pad=.8))
    scar(a, 16, 13)
    a.set_xlabel("Distance east (km)")
    a.set_ylabel("Distance north (km)")
    a.set_title(f"{len(g)} units that no open radar pass sees well lie above mapped settlement")
    a.text(.012, .03, "GAPS IN OBSERVATION, NOT DANGER", transform=a.transAxes, fontsize=9, weight="bold", va="bottom", zorder=7, bbox=dict(fc="white", ec="black", lw=.8, pad=3))
    hd = [Line2D([], [], marker="o", mfc="none", mec="#B5179E", mew=1.2, ls="", ms=6), Patch(fc="#8FB3CC"), Line2D([], [], marker=".", color="#7A5200", ls="", ms=4), Line2D([], [], color="#1D4E89", lw=1.2)]
    foot(k_, hd, [f"Unseen, settlement within 10 km down the flow path: {len(g)} units, {g.area_km2.sum():.0f} km²", f"Unseen, none mapped within 10 km: {int((bl & ~p).sum())} units, {u.area_km2[bl & ~p].sum():.0f} km²", "Mapped settlement", "River draining over 100 km²"], "Settlement is mapped less completely in China. © OpenStreetMap contributors, Overture Maps Foundation.\n" + CREDIT)
    f.savefig(F + "map_b_unseen_above_people.png", dpi=200)
    check_figure(f, F + "map_b_unseen_above_people.png", final_width_in=7.2, min_pt=7)
    plt.close(f)


def optical():
    # Shows: Optical check: 20 satellite pictures of randomly chosen moving units, grouped by what they look like. 13 glacier, 3 debris, 1 rock slope, 3 nothing clear.
    # Methods: optical_check_20.png
    # 1. Twenty of the 90 moving units were drawn at random with a fixed seed.
    # 2. For each, the clearest Sentinel-2 scene of autumn 2026 was cut around the flagged part.
    # 3. Contrast was enhanced locally so that ice and rock both show texture.
    # 4. One reader labelled each picture before seeing the glacier inventory.
    os.environ["CAT_OUT"] = F
    import sheet as S
    apply_figure_style()
    ck = pd.read_csv(F + "checks.csv").set_index("unit_id")
    W = {"glacier": "Glacier", "debris": "Debris", "rock_slope": "Rock slope", "nothing_clear": "Nothing clear"}
    od = sorted(range(len(S.M)), key=lambda i: (list(W).index(ck.result[S.M.unit_id[i]]), i))
    f = plt.figure(figsize=(7.1, 7.0), layout="constrained")
    gs = f.add_gridspec(5, 5, height_ratios=[1, 1, 1, 1, .42])
    ax = np.array([[f.add_subplot(gs[r, c]) for c in range(5)] for r in range(4)])
    k_ = f.add_subplot(gs[4, :])
    for a, i in zip(ax.flat, od):
        m = S.panel(a, i, .8)
        a.set_title(W[ck.result[m.unit_id]], fontsize=8, pad=2)
        a.text(.03, .03, m.unit_id[3:], transform=a.transAxes, fontsize=7, color="white", bbox=dict(fc="black", ec="none", alpha=.6, pad=1))
    hd = [Line2D([], [], color="#C9A600", lw=1.4), Line2D([], [], color="#00A9BD", lw=1.4, ls="--")]
    foot(k_, hd, ["Unit", "Zone flagged by the NISAR screen (none drawn = flagged by InSAR)"], "Each picture is 2.6 km wide, north up, contrast enhanced. One reader (AI), one image each, 26 Oct or 25 Nov 2026.\nContains modified Copernicus Sentinel data 2026. Zones: Meena 2026, CC BY 4.0.")
    f.savefig(F + "optical_check_20.png", dpi=200)
    check_figure(f, F + "optical_check_20.png", final_width_in=7.2, min_pt=7)
    plt.close(f)


for w in which:
    globals()[w]()
