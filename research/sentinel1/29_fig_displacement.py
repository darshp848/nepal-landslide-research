"""s1slc_displacement.png from displacement.csv: rock part of the scar, registered test (left) and summed method (right), 2026 and other summers."""
import csv
import datetime as dt

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.dates as md  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

from s1 import D, R  # noqa: E402

rows = [r for r in csv.DictReader(open(D / "displacement.csv")) if r["part"] == "rock" and int(r["days"]) == 12 and r["range_m"] != ""]
FAIL = dt.datetime(2026, 8, 26, 2, 52)
ST = {("19", "2026"): ("#d1590b", "o", "2026, track 19"), ("121", "2026"): ("#1f5a99", "s", "2026, track 121"),
      ("19", "2018"): ("#6b6b6b", "^", "2018, track 19 (no collapse)"), ("19", "2025"): ("#6b6b6b", "D", "2025, track 19 (no collapse)")}
fig, ax = plt.subplots(1, 2, figsize=(9.6, 4.2), sharey=True, layout="constrained")
for a, meth, ttl in ((ax[0], "frozen", "Registered test: median of matching points"), (ax[1], "summed", "Exploratory: correlation surfaces added first")):
    for (tr, y), (col, mk, lab) in ST.items():
        q = [r for r in rows if r["method"] == meth and r["track"] == tr and r["start"][:4] == y]
        if not q:
            continue
        mid = [(dt.datetime.strptime(r["start"], "%Y%m%d") + dt.timedelta(days=6)).replace(year=2026) for r in q]
        a.errorbar(mid, [100 * float(r["range_m"]) for r in q], yerr=[200 * float(r["sd_m"]) for r in q], fmt=mk, ms=6, color=col, mfc=col if y == "2026" else "w",
                   capsize=3, lw=1.2, label=lab)
    a.axhline(0, color="k", lw=.7)
    a.axvline(FAIL, color="k", ls="--", lw=1)
    a.annotate("collapse\n26 Aug", (FAIL, 1), xycoords=("data", "axes fraction"), xytext=(-4, -4), textcoords="offset points", ha="right", va="top", fontsize=8)
    a.set_title(ttl, fontsize=10, loc="left")
    a.xaxis.set_major_formatter(md.DateFormatter("%d %b"))
    a.xaxis.set_major_locator(md.DayLocator(bymonthday=(1, 15)))
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
ax[0].set_ylabel("Rock motion in 12 days, cm\n(away from the satellite, downslope here)")
h = {l: k for a in ax for k, l in zip(*a.get_legend_handles_labels())}
ax[1].legend(h.values(), h.keys(), frameon=False, fontsize=8, loc="upper left")
yr = sorted({r["start"][:4] for r in rows})
fig.supxlabel("Points sit at the middle of each 12-day pair. Bars: 2 standard deviations, from matched control slopes (left) and from equally weak-matching areas (right).\n"
              f"Left, track 121: no result (7 points, minimum 8). Contains modified Copernicus Sentinel data [{', '.join(yr)}].", fontsize=6.8, x=.01, ha="left")
fig.savefig(R / "figures/s1slc_displacement.png", dpi=160)
print("saved", len(rows), "points", np.unique([r["method"] for r in rows]))
