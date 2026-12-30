"""Figure: (left) velocity vs time before failure for the digitised failures; (right) 12-day mean velocity reached by
non-failed episodes against the run-up of the failure on the same slope. Run through code/runlocal.py."""
import csv
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = "./data/forecast/"
curves = json.load(open(D + "fit_curves.json"))
rows = list(csv.DictReader(open(D + "fits.csv")))
col = {"vajont": "#1b6ca8", "preonzo": "#c0392b", "veslemannen": "#2e8b57", "stampa": "#8e44ad"}
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
seen = set()
for sid, (tc, v, par) in curves.items():
    k = next(k for k in col if sid.startswith(k))
    ax[0].loglog(tc, v, "-", color=col[k], lw=0.9, alpha=0.7, label=None if k in seen else k.capitalize())
    seen.add(k)
t = np.array([0.1, 300])
for a, ls in ((1.7, ":"), (2.0, "--"), (2.3, "-.")):
    ax[0].loglog(t, 30 * t ** (-1 / (a - 1)), ls, color="k", lw=1, label="alpha = %.1f slope" % a)
ax[0].set_xlabel("time before failure (days)")
ax[0].set_ylabel("velocity (mm/day)")
ax[0].set_title("Failed slopes: 29 sensor series, 4 slopes")
ax[0].invert_xaxis()
ax[0].legend(fontsize=8)
ax[0].grid(alpha=0.3, which="both")

f = lambda r, k: float(r[k]) if r.get(k) not in (None, "", "inf", "-inf", "nan") else np.nan
x = 0
ticks = []
for site, pts in (("preonzo", ["E1", "E2", "E3", "E4", "E5"]), ("veslemannen", ["Pts_01", "Pts_03", "Pts_06"])):
    for p in pts:
        fail = [r for r in rows if r["id"].startswith(site + "20") and r["failed"] == "1" and ("_%s_" % p) in r["id"]]
        epi = [r for r in rows if r["id"].startswith(site) and r["failed"] == "0" and ("_%s_" % p) in r["id"]]
        if not fail:
            continue
        for L, m in ((14, "v"), (7, "s"), (3, "D"), (1, "^")):
            ax[1].semilogy(x, f(fail[0], "V12_L%d_mm_d" % L), m, color=col[site], ms=7,
                           label=("failure run-up, %d d before" % L) if x == 0 else None)
        for r in epi:
            ax[1].semilogy(x + 0.25, f(r, "Vnat_max_mm_d"), "o", mfc="none", color="k", ms=7,
                           label="peak of an episode that did not fail" if (x == 0 and r is epi[0]) else None)
        ticks.append((x, "%s\n%s" % (site[:6], p)))
        x += 1
ax[1].set_xticks([a for a, _ in ticks])
ax[1].set_xticklabels([b for _, b in ticks], fontsize=7)
ax[1].set_ylabel("12-day mean velocity (mm/day)")
ax[1].set_title("Same sensor: failure run-up vs earlier episodes without failure")
ax[1].legend(fontsize=7)
ax[1].grid(alpha=0.3, which="both")
fig.tight_layout()
fig.savefig("./figures/forecast_fits.png", dpi=130)
print("saved")
