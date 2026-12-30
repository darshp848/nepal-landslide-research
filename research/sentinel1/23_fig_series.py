"""Two figures from the tables (no new processing):
s1slc_displacement.png  rock motion per pair against the smallest detectable motion, frozen chips and small chips, 2026 and other summers
s1slc_coherence.png     coherence excess of the source rock per pair against matched control slopes, 2026 and comparison years"""
import csv
import datetime as dt

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.dates as md  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

from s1 import D, R  # noqa: E402

BLUE, ORANGE, GREY, TEAL = "#1f5a99", "#d1590b", "#8a8a8a", "#2a9d8f"
FAIL = dt.datetime(2026, 8, 26, 2, 52)
rd = lambda f: list(csv.DictReader(open(D / f)))  # noqa: E731
day = lambda s: dt.datetime.strptime(s, "%Y%m%d")  # noqa: E731
num = lambda s: float(s) if s not in ("", "nan") else np.nan  # noqa: E731

rows = [r for f in ("displacement_T019.csv", "displacement_T019_small.csv") if (D / f).exists() for r in rd(f)]
sel = [r for r in rows if r["part"] == "rock" and int(r["days"]) <= 14]
fig, ax = plt.subplots(figsize=(7.6, 4.2), layout="constrained")
for chip, col, dx, lab in (("frozen", BLUE, -.9, "registered test (chips 670 x 380 m)"), ("small", ORANGE, .9, "check with quarter-size chips")):
    q = [r for r in sel if r["chip"] == chip and r["start"][:4] == "2026" and r["los_m"] != ""]
    if not q:
        continue
    t = [day(r["start"]) + (day(r["end"]) - day(r["start"])) / 2 + dt.timedelta(days=dx) for r in q]
    v = np.array([100 * num(r["los_m"]) for r in q])
    e = np.array([100 * num(r["smallest_detectable_m"]) for r in q])
    ax.errorbar(t, v, yerr=e, fmt="o", ms=5, color=col, capsize=3, lw=1.2, label=lab)
    for a, b, r in zip(t, v, q):
        ax.annotate(f"n={r['points']}", (a, b), xytext=(-6 if dx < 0 else 6, 5), textcoords="offset points", fontsize=7, color=col, ha="right" if dx < 0 else "left")
ax.axhline(0, color="k", lw=.7)
ax.axvline(FAIL, color="k", ls="--", lw=1)
ax.annotate("collapse\n26 Aug", (FAIL, 1), xycoords=("data", "axes fraction"), xytext=(-4, -4), textcoords="offset points", ha="right", va="top", fontsize=8)
ax.set_ylabel("Rock motion in 12 days, cm\n(away from the satellite, downslope here)")
ax.xaxis.set_major_formatter(md.DateFormatter("%d %b"))
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_title("Sentinel-1 track 19: the rock part of the scar in 2026", fontsize=10, loc="left")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.supxlabel("Bars: 3 x the scatter of matched control slopes (smallest detectable motion). n = points that still matched. "
              "Contains modified Copernicus Sentinel data [2026].", fontsize=6.5, x=.01, ha="left")
plt.close(fig)  # replaced by 29_fig_displacement.py, which also shows other summers

s =[r for r in rd("scan.csv") if r["kind"] == "coh"]
fig, ax = plt.subplots(1, 2, figsize=(9.4, 4), sharey=True, layout="constrained")
for a, tr in zip(ax, ("19", "121")):
    for y, col, mk in (("2018", GREY, "s"), ("2024", GREY, "^"), ("2025", GREY, "D"), ("2026", ORANGE, "o")):
        q = [r for r in s if r["track"] == tr and r["year"] == y]
        t = [(day(r["pair"].split("_")[2])).replace(year=2026) for r in q]
        v = [num(r["rock_mean"]) - num(r["rock_ctrl_median"]) for r in q]
        a.plot(t, v, mk + "-", color=col, ms=6 if y == "2026" else 4, lw=1.8 if y == "2026" else .8, label=y, zorder=3 if y == "2026" else 2, mfc=col if y in ("2026", "2025") else "w")
    q = [r for r in s if r["track"] == tr and r["year"] == "2026"]
    t = [day(r["pair"].split("_")[2]) for r in q]
    e = np.array([3 * num(r["rock_ctrl_sd"]) for r in q])
    a.fill_between(t, -e, e, color=TEAL, alpha=.18, lw=0, label="control slopes 2026, 3 sd")
    a.axhline(0, color="k", lw=.6)
    a.axvline(FAIL, color="k", ls="--", lw=1)
    a.set_title(f"Track {tr}", fontsize=10, loc="left")
    a.xaxis.set_major_formatter(md.DateFormatter("%d %b"))
    a.tick_params(axis="x", labelsize=8)
    for k in ("top", "right"):
        a.spines[k].set_visible(False)
ax[0].set_ylabel("Coherence of the source rock minus control slopes\n(other years' normal already removed)", fontsize=8.5)
ax[0].legend(frameon=False, fontsize=8, loc="lower left")
fig.supxlabel("Each point sits at the end date of its pair. Dashed: collapse, 26 Aug 2026. Contains modified Copernicus Sentinel data [2018, 2024, 2025, 2026].",
              fontsize=6.5, x=.01, ha="left")
fig.savefig(R / "figures/s1slc_coherence.png", dpi=160)
print("saved")
