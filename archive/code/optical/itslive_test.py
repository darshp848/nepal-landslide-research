"""ITS_LIVE speed history: target glacier front against 30 control tongues.

Test fixed before looking at the target:
  annual velocity of a patch = component-wise median of vx, vy over the 25 cells and all pairs of 60-400 days whose midpoint is in that year,
  needing at least 20 pairs with >= 5 valid cells; speed = hypot of the medians (component medians avoid the positive bias of |v|).
  Statistic A = Theil-Sen trend of annual speed 2017-2024 (m/yr per yr); statistic B = last 12 months of the cube minus the 2017-2023 median.
  The target is called anomalous only if A or B ranks 1st of all patches with a valid value (one-sided p about 1/31 = 0.03 each).
  Noise = 1.4826 * MAD of patch-year residuals about the patch median over controls.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import DATA, FIG
from scipy.stats import theilslopes

z = np.load(f"{DATA}/itslive_patches.npz")
P = json.load(open(f"{DATA}/patches.json"))
yr = 1970 + z["mid_date"] / 365.25
dt = z["date_dt"]
mask = lambda a: np.where(a == -32767, np.nan, a).astype("f4")
vx, vy = mask(z["vx"]).reshape(len(yr), 31, 25), mask(z["vy"]).reshape(len(yr), 31, 25)
n = np.isfinite(vx).sum(2)
with np.errstate(all="ignore"):
    px, py = np.nanmedian(vx, 2), np.nanmedian(vy, 2)
good = (n >= 5) & (dt[:, None] >= 60) & (dt[:, None] <= 400)
print("cube ends (mid-date)", yr.max().round(2), "; usable pairs target", good[:, 0].sum(), "controls median", int(np.median(good[:, 1:].sum(0))))


def speed(sel, k):
    g = sel & good[:, k]
    if g.sum() < 20:
        return np.nan, np.nan, np.nan
    a, b = np.median(px[g, k]), np.median(py[g, k])
    # scatter of the median, from the spread along the flow direction
    s = 1.4826 * np.median(abs((px[g, k] - a))) / np.sqrt(g.sum()) * 1.25
    return np.hypot(a, b), np.degrees(np.arctan2(a, b)) % 360, s


years = np.arange(2014, 2025)
V = np.array([[speed((yr >= y) & (yr < y + 1), k)[0] for y in years] for k in range(31)])
end = yr[good.any(1)].max()
last = np.array([speed(yr > end - 1, k)[0] for k in range(31)])
allv = [speed(yr >= 2017, k) for k in range(31)]
sel = years >= 2017
A = np.array([theilslopes(v[sel][np.isfinite(v[sel])], years[sel][np.isfinite(v[sel])])[0] if np.isfinite(v[sel]).sum() >= 5 else np.nan for v in V])
base = np.nanmedian(V[:, (years >= 2017) & (years < 2024)], 1)
Bst = last - base
res = V[1:, sel] - np.nanmedian(V[1:, sel], 1)[:, None]
noise = 1.4826 * np.nanmedian(abs(res))
rank = lambda a: (int((a[np.isfinite(a)] > a[0]).sum()) + 1, int(np.isfinite(a).sum()))
print("target annual", dict(zip(years.tolist(), V[0].round(1))), "all-time", np.round(allv[0], 2))
print("patch-year noise (controls) m/yr", round(float(noise), 2))
print("A trend target", A[0].round(3), "rank", rank(A), "controls 5/50/95%", np.nanpercentile(A[1:], [5, 50, 95]).round(2))
print("B last-year change target", Bst[0].round(2), "rank", rank(Bst), "controls 5/50/95%", np.nanpercentile(Bst[1:], [5, 50, 95]).round(2))
print("speeds since 2017: target", round(allv[0][0], 1), "controls", np.round(sorted(a[0] for a in allv[1:]), 1))
for k in np.argsort(-np.nan_to_num(A))[:5]:
    print(P[k]["id"], "A", A[k].round(2), "B", Bst[k].round(2), "speed", round(allv[k][0], 1))

# target per cell: where is it moving?
g = (dt >= 60) & (dt <= 400) & (yr >= 2017)
mx, my = np.nanmedian(vx[g][:, 0], 0).reshape(5, 5), np.nanmedian(vy[g][:, 0], 0).reshape(5, 5)
print("target cells speed m/yr\n", np.hypot(mx, my).round(1), "\nvalid pairs\n", np.isfinite(vx[g][:, 0]).sum(0).reshape(5, 5))
json.dump(dict(cube_end=float(end), years=years.tolist(), target=V[0].tolist(), trend=A.tolist(), last_change=Bst.tolist(), noise=float(noise),
               ids=[p["id"] for p in P]), open(f"{DATA}/itslive_result.json", "w"))

fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw=dict(width_ratios=[2, 1]))
for k in range(1, 31):
    ax[0].plot(years + .5, V[k], color="0.75", lw=0.8, label="30 control tongues" if k == 1 else None)
ax[0].plot(years + .5, V[0], "o-", color="#c0392b", lw=2, label="Collapse source, glacier front")
ax[0].axvline(end, color="k", ls=":", lw=1)
ax[0].text(end + 0.05, ax[0].get_ylim()[1] * 0.93, f"cube ends\n{end:.1f}", fontsize=8, va="top")
ax[0].axvline(2026.65, color="#c0392b", ls="--", lw=1)
ax[0].text(2026.6, ax[0].get_ylim()[1] * 0.93, "collapse", fontsize=8, va="top", ha="right", color="#c0392b")
ax[0].set(xlabel="Year", ylabel="Speed, m/yr", title="ITS_LIVE annual median speed (pairs of 60-400 days)")
ax[0].legend(loc="upper left", fontsize=8)
ax[1].hist(A[1:][np.isfinite(A[1:])], 15, color="0.75")
ax[1].axvline(A[0], color="#c0392b", lw=2)
ax[1].set(xlabel="Trend 2017-2024, m/yr per yr", ylabel="Control tongues", title=f"Target trend ranks {rank(A)[0]} of {rank(A)[1]}")
plt.tight_layout()
plt.savefig(f"{FIG}/optical_itslive.png", dpi=110)
