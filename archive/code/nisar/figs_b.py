"""Figure 4: holdout alert rates by region, and downhill against uphill alerts. Reads rates.json and the per-pair results only."""
import glob
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = "."
H = f"{R}/data/nisar/holdout/h01d"  # six regions, Alaska rescored
INK, INK2, GRID, BLUE, ORANGE = "#191919", "#666666", "#dddddd", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.titlesize": 10, "axes.titlelocation": "left"})
q = json.load(open(f"{H}/rates.json"))["phase"]
res = [json.load(open(f)) for f in sorted(glob.glob(f"{H}/res/*.json"))]
res = [r for r in res if r["kind"] not in ("event", "known")]
names = [n for n in ("Himalaya", "Karakoram", "Pamir", "Alps", "Alaska", "Andes") if q.get(n)]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.35))
for i, n in enumerate(names):
    for j, w in enumerate(sorted({r["window"] for r in res if r["region"] == n})):
        s = [r for r in res if r["window"] == w]
        e = sum(r["phase"]["observable_km2"] * r["dt"] / 30.44 for r in s) / 1000
        if e > 0:
            ax[0].plot(sum(not c["is_glacier"] for r in s for c in r["phase"]["clusters"]) / e, i + 0.2 * (j - 1), "o", ms=8, mfc=BLUE if s[0]["kind"] == "ice" else ORANGE, mec="white", mew=1.5, zorder=3)
    ax[0].plot([q[n]["rate"]] * 2, [i - 0.3, i + 0.3], color=INK, lw=2, zorder=2)
i = len(names)
b = max((q["all"][k] for k in ("window", "region", "region_month") if k in q["all"]), key=lambda v: v[1] / v[0])
ax[0].plot(b[:2], [i, i], color=INK2, lw=2)
ax[0].plot(q["all"]["rate"], i, "s", ms=9, mfc=INK, mec="white", mew=1.5)
ax[0].text(q["all"]["rate"], i - 0.38, f"{q['all']['rate']:.0f} (95 % {b[0]:.0f} to {b[1]:.0f})", ha="center", fontsize=8.5)
ax[0].set_yticks(range(i + 1), names + ["all windows"])
ax[0].set_ylim(i + 0.5, -0.6)
ax[0].set_xlim(left=0)
ax[0].xaxis.grid(True, color=GRID, lw=0.8)
ax[0].set_axisbelow(True)
ax[0].tick_params(axis="y", length=0)
ax[0].set_xlabel("alerts per 1,000 observable km² per month")
ax[0].set_title("Alerts away from Langtang, none followed by a known failure")
ax[0].plot([], [], "o", color=BLUE, label="window on a glacier")
ax[0].plot([], [], "o", color=ORANGE, label="window with little ice")
ax[0].plot([], [], "|", color=INK, ms=12, mew=2, label="region rate")
ax[0].legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=3)
al = [(r, c) for r in res for c in r["phase"]["clusters"] if not c["is_glacier"] and abs(c["los_down"]) >= 0.2]
for i, n in enumerate(names):
    d = sum(r["region"] == n and c["sign"] * c["los_down"] > 0 for r, c in al)
    u = sum(r["region"] == n and c["sign"] * c["los_down"] < 0 for r, c in al)
    ax[1].barh(i - 0.18, d, height=0.3, color=BLUE)
    ax[1].barh(i + 0.18, u, height=0.3, color=ORANGE)
    m = max(1, max(d, u))
    ax[1].text(d, i - 0.18, f" {d}", va="center", fontsize=8)
    ax[1].text(u, i + 0.18, f" {u}", va="center", fontsize=8)
ax[1].set_yticks(range(len(names)), names)
ax[1].set_ylim(len(names) - 0.5, -0.6)
ax[1].tick_params(axis="y", length=0)
ax[1].set_xlabel("alerts")
ax[1].set_title("Half the alerts have the wrong sign for creep")
ax[1].plot([], [], "s", color=BLUE, label="downhill sign")
ax[1].plot([], [], "s", color=ORANGE, label="uphill sign")
ax[1].legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2)
plt.savefig(f"{R}/figures/nisar_4_holdout.png", dpi=170, bbox_inches="tight")
