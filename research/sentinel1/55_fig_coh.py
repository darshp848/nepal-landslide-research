"""figures/s1slc_coherence.png from the corrected coherence table: raw values on top, adjusted below."""
import csv
import datetime as dt
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as md  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

R = pathlib.Path(".")
rows = list(csv.DictReader(open(R / "data/s1slc/coherence_corrected.csv")))
GREY, ORANGE, TEAL = "#8a8a8a", "#d1495b", "#00798c"
FAIL = dt.datetime(2026, 8, 26, 2, 52)
fig, ax = plt.subplots(2, 2, figsize=(9.4, 6.6), sharex=True, sharey="row", layout="constrained")
for j, tr in enumerate(("019", "121")):
    for y, mk in (("2018", "s"), ("2024", "^"), ("2025", "D"), ("2026", "o")):
        q = [r for r in rows if r["pair"][1:4] == tr and r["pair"][5:9] == y]
        t = [dt.datetime.strptime("2026" + r["pair"][18:22], "%Y%m%d") for r in q]
        new = y == "2026"
        kw = dict(color=ORANGE if new else GREY, ms=6 if new else 4, lw=1.8 if new else .8, zorder=3 if new else 2, mfc=(ORANGE if new else GREY) if y in ("2026", "2025") else "w")
        ax[0, j].plot(t, [float(r["raw_source"]) for r in q], mk + "-", label=f"source rock {y}", **kw)
        ax[1, j].plot(t, [float(r["adj_source"]) if r["adj_source"] else float("nan") for r in q], mk + "-", **kw)
        if new:
            ax[0, j].plot(t, [float(r["raw_control_median"]) for r in q], "-", color=TEAL, lw=1.6, label="similar slopes 2026, median")
            ax[1, j].plot(t, [float(r["adj_control_median"]) for r in q], "-", color=TEAL, lw=1.6)
    ax[0, j].axhspan(.28, .35, color="k", alpha=.10, lw=0)
    ax[0, j].set_title(f"Track {int(tr)}", fontsize=10, loc="left")
    for a in ax[:, j]:
        a.axvline(FAIL, color="k", ls="--", lw=1)
        a.xaxis.set_major_formatter(md.DateFormatter("%d %b"))
        a.tick_params(labelsize=8)
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
    ax[1, j].axhline(0, color="k", lw=.6)
ax[0, 0].text(dt.datetime(2026, 7, 4), .29, "fully changed ground", fontsize=7.5, color="#444")
ax[0, 0].set_ylabel("Raw coherence", fontsize=9)
ax[1, 0].set_ylabel("Same weeks of other years and\nsimilar cells removed", fontsize=9)
fig.legend(*ax[0, 1].get_legend_handles_labels(), loc="outside upper center", ncol=5, frameon=False, fontsize=8)
fig.supxlabel("Each point sits at the end date of its pair. Dashed: collapse, 26 Aug 2026. Contains modified Copernicus Sentinel data [2018, 2024, 2025, 2026].", fontsize=6.5, x=.01, ha="left")
fig.savefig(R / "figures/s1slc_coherence.png", dpi=160)
print("saved")
