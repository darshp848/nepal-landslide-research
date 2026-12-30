"""Figure 5: R05, what NISAR offsets say on ordinary slopes against the slopes that failed. Reads watch_rates.json and the saved readings only."""
import glob
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = "."
O = f"{R}/data/nisar/holdout/watch"
INK, INK2, GRID, BLUE, ORANGE = "#191919", "#666666", "#dddddd", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "axes.titlelocation": "left"})
q = json.load(open(f"{O}/watch_rates.json"))
G = [json.load(open(f)) for f in sorted(glob.glob(f"{O}/goff/*.json"))]
v = np.array([r["down"] for g in G if g["kind"] != "event" for r in g["rows"] or [] if "down" in r])
fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.1), gridspec_kw=dict(width_ratios=[1.35, 1], wspace=0.32))
b = np.arange(-100, 101, 5)
n, _ = np.histogram(np.clip(v, -99.9, 99.9), b)
c = 0.5 * (b[1:] + b[:-1])
ax[0].bar(c, np.where(n > 0, n, np.nan), width=4.2, color=[BLUE if x > 0 else ORANGE for x in c])
ax[0].set_yscale("log")
top = n.max() * 40
ax[0].set_ylim(0.7, top)
ev = q.get("events", [])
pick = []
for w, nm in (("Event_Langtang_098A", "Langtang scar, last pair"), ("Event_Chamar_098A", "Chamar, last measured pair"), ("Event_Wanlixi_111A", "Wanlixi, last measured pair")):
    s = [e for e in ev if e["window"] == w and e["down"] is not None]
    if s:
        pick.append((max(s, key=lambda e: e["d1"])["down"], nm))
for i, (x, nm) in enumerate(pick):
    y = n.max() * (2.2, 5.5, 14)[i]
    ax[0].plot([x, x], [0.7, y], color=INK, lw=1.2, ls=(0, (3, 2)))
    ax[0].plot([x], [y], "o", ms=6, color=INK)
    ax[0].text(x - 3, y, f"{nm}: {x:+.0f} cm", va="center", ha="right", fontsize=8.5, bbox=dict(fc="white", ec="none", pad=1.2), zorder=5)
ax[0].plot([40, 40], [0.7, 900], color=INK2, lw=0.9)
ax[0].text(41.5, 600, "40 cm", fontsize=8, color=INK2)
ax[0].set_xlabel("reading of one slope in one pair, cm; end bars hold all beyond 100")
ax[0].set_ylabel("slope-pairs (log scale)")
ax[0].set_title(f"{len(v):,} readings of ordinary slopes, six regions")
ax[0].yaxis.grid(True, color=GRID, lw=0.7)
ax[0].set_axisbelow(True)
names = ["Himalaya", "Karakoram", "Pamir", "Alps", "Alaska", "Andes"]
names = [k for k in names if q.get(f"main40 {k}")]
lab = names + ["all windows"]
for i, k in enumerate(lab):
    m = q["main40" if k == "all windows" else f"main40 {k}"]
    ax[1].plot(m["down_pct"], i - 0.13, "o", ms=8, color=BLUE, mec="white", mew=1.2, zorder=3)
    ax[1].plot(m["up_pct"], i + 0.13, "o", ms=8, color=ORANGE, mec="white", mew=1.2, zorder=3)
m = q["main40"]
ax[1].plot(m["down_ci"], [len(names) - 0.13] * 2, color=INK2, lw=2, zorder=2)
hi = max([5.6] + [1.15 * q[f"main40 {k}"][s] for k in names for s in ("down_pct", "up_pct")] + [1.05 * m["down_ci"][1]])
for x, t in ((1, "useful below 1 %"), (5, "not useful above 5 %")):
    ax[1].axvline(x, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax[1].text(x + 0.01 * hi, -0.75, t, fontsize=8, color=INK2)
ax[1].set_xlim(0, hi)
ax[1].set_ylim(len(lab) - 0.5, -1.0)
ax[1].set_yticks(range(len(lab)), lab)
ax[1].spines["left"].set_visible(False)
ax[1].tick_params(axis="y", length=0)
ax[1].set_xlabel("share of measured slope-pairs reading 40 cm or more, %")
ax[1].set_title("How often an ordinary slope says yes")
ax[1].plot([], [], "o", color=BLUE, label="downslope")
ax[1].plot([], [], "o", color=ORANGE, label="upslope (noise control)")
ax[1].legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.15), ncol=2)
plt.savefig(f"{R}/figures/nisar_5_watched_slope.png", dpi=170, bbox_inches="tight")
print("drawn", pick)
