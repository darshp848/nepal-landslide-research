"""Secondary ITS_LIVE tests, added after the first test showed the 5x5 patch median mixes glacier and rock (declared as post hoc).

S1 glacier: per patch keep the 5 cells with the fastest long-term (2017-2024) median speed, same rule for target and controls; trend and
   last-12-month change of their mean annual speed, absolute and as % of long-term speed; only patches whose fast cells exceed 5 m/yr.
S2 rock: 3x3-cell patch on the rock spur that failed, against 30 ice-free slopes of similar elevation and slope.
Decision rule as before: anomalous only if the target ranks 1st.
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import zarr
from common import DATA, FIG
from scipy import ndimage as ndi
from scipy.stats import theilslopes

U = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
SPUR = (355550, 3129880)
years = np.arange(2014, 2025)
mask = lambda a: np.where(a == -32767, np.nan, a).astype("f4")


def annual(vx, vy, yr, dt):
    """vx, vy: time x cell. Returns year x cell component medians (plus last 12 months) with a 20-pair minimum."""
    ok = (dt >= 60) & (dt <= 400)
    end = yr[ok].max()
    out = []
    for lo, hi in [(y, y + 1) for y in years] + [(end - 1, 9999), (2017, 2025)]:
        g = ok & (yr >= lo) & (yr < hi)
        c = np.isfinite(vx[g]).sum(0) >= 20
        a, b = np.nanmedian(vx[g], 0), np.nanmedian(vy[g], 0)
        out.append(np.where(c, np.hypot(a, b), np.nan))
    return np.array(out)


def stats(s):
    """s: year+2 series. Theil-Sen trend 2017-2024 and last 12 months minus the 2017-2023 median."""
    v = s[:len(years)]
    m = (years >= 2017) & np.isfinite(v)
    t = theilslopes(v[m], years[m])[0] if m.sum() >= 5 else np.nan
    return t, s[len(years)] - np.nanmedian(v[(years >= 2017) & (years < 2024)])


rank = lambda a: f"{int((a[np.isfinite(a)] > a[0]).sum()) + 1} of {int(np.isfinite(a).sum())}"
z = np.load(f"{DATA}/itslive_patches.npz")
yr, dt = 1970 + z["mid_date"] / 365.25, z["date_dt"]
vx, vy = mask(z["vx"]).reshape(len(yr), 31, 25), mask(z["vy"]).reshape(len(yr), 31, 25)
S = []
for k in range(31):
    a = annual(vx[:, k], vy[:, k], yr, dt)
    top = np.argsort(-np.nan_to_num(a[-1]))[:5]
    S.append(np.nanmean(a[:, top], 1))
S = np.array(S)
fast = S[:, -1] > 5
q = np.array([stats(s) for s in S])
q[~fast] = np.nan
rel = q / S[:, -1:] * 100
print("S1 glacier fast cells: target speed", S[0, -1].round(1), "m/yr; patches >5 m/yr:", fast.sum(), "control speeds", np.sort(S[1:, -1][fast[1:]]).round(0))
print(" target series", dict(zip(years.tolist(), S[0, :len(years)].round(1))), "last 12 mo", S[0, len(years)].round(1))
print(" trend", q[0, 0].round(2), "m/yr2 rank", rank(q[:, 0]), "; %/yr", rel[0, 0].round(1), "rank", rank(rel[:, 0]), "ctl 5/50/95 %/yr", np.nanpercentile(rel[1:, 0], [5, 50, 95]).round(1))
print(" last change", q[0, 1].round(1), "rank", rank(q[:, 1]), "; %", rel[0, 1].round(0), "rank", rank(rel[:, 1]), "ctl 5/50/95 %", np.nanpercentile(rel[1:, 1], [5, 50, 95]).round(0))

f = f"{DATA}/itslive_rock.npz"
g = zarr.open_group(U, mode="r")
x, y = g["x"][:], g["y"][:]
if not os.path.exists(f):
    ice = g["landice"][:] == 1
    dem = np.load(f"{DATA}/dem_299992_3199927_120.npy")
    gy, gx = np.gradient(dem, 120)
    b3 = lambda a: ndi.uniform_filter(a.astype("f4"), 3)
    el, sl, fr = b3(dem), np.degrees(np.arctan(np.hypot(b3(gx), b3(gy)))), b3(ice)
    X, Y = np.meshgrid(x, y)
    j0, i0 = np.argmin(abs(y - SPUR[1])), np.argmin(abs(x - SPUR[0]))
    print("spur patch elev, slope, ice", el[j0, i0].round(), sl[j0, i0].round(1), fr[j0, i0].round(2))
    D = np.hypot((el - el[j0, i0]) / 300, (sl - sl[j0, i0]) / 6)
    D[(fr > 0) | (X < 340000) | (X > 376000) | (Y < 3113000) | (Y > 3143000) | (np.hypot(X - SPUR[0], Y - SPUR[1]) < 1500)] = 99
    pk = [(j0, i0)]
    while len(pk) < 31:
        j, i = np.unravel_index(np.argmin(D), D.shape)
        pk.append((j, i))
        D[np.hypot(X - x[i], Y - y[j]) < 1200] = 99
    with ThreadPoolExecutor(6) as ex:
        r = list(ex.map(lambda a: g[a[1]][:, a[0][0] - 1:a[0][0] + 2, a[0][1] - 1:a[0][1] + 2], [(p, k) for p in pk for k in ("vx", "vy")]))
    rx, ry = np.stack(r[0::2], 1), np.stack(r[1::2], 1)
    ok = (rx != -32767).any(axis=(1, 2, 3))
    np.savez_compressed(f, vx=rx[ok], vy=ry[ok], pk=np.array([(int(j), int(i), x[i], y[j]) for j, i in pk]), mid=g["mid_date"][:][ok], dt=g["date_dt"][:][ok])
r = np.load(f)
yr2, dt2 = 1970 + r["mid"] / 365.25, r["dt"]
R = []
for k in range(31):
    # pool the 9 cells of a rock patch: rigid block, so the median over cells is the right average here
    with np.errstate(all="ignore"):
        a, b = np.nanmedian(mask(r["vx"][:, k]).reshape(len(yr2), 9), 1), np.nanmedian(mask(r["vy"][:, k]).reshape(len(yr2), 9), 1)
    R.append(annual(a[:, None], b[:, None], yr2, dt2)[:, 0])
R = np.array(R)
q2 = np.array([stats(s) for s in R])
print("S2 rock spur: series", dict(zip(years.tolist(), R[0, :len(years)].round(1))), "last", R[0, len(years)].round(1), "long-term", R[0, -1].round(2), "rank", rank(R[:, -1]))
print(" controls long-term speed 5/50/95", np.nanpercentile(R[1:, -1], [5, 50, 95]).round(1), "trend", q2[0, 0].round(2), rank(q2[:, 0]), "last", q2[0, 1].round(2), rank(q2[:, 1]))
json.dump(dict(years=years.tolist(), glacier=S.tolist(), rock=R.tolist()), open(f"{DATA}/itslive_secondary.json", "w"))

fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
for a, M, t in ((ax[0], np.where(fast[:, None], S, np.nan), "Glacier: 5 fastest cells per patch"), (ax[1], R, "Rock: spur against 30 ice-free slopes")):
    for k in range(1, 31):
        a.plot(years + .5, M[k, :len(years)], color="0.75", lw=0.8, label="Controls" if k == 1 else None)
    a.plot(years + .5, M[0, :len(years)], "o-", color="#c0392b", lw=2, label="Collapse source")
    a.set(xlabel="Year", ylabel="Speed, m/yr", title=t, ylim=(0, None))
    a.plot([], [])
    a.legend(fontsize=8)
plt.tight_layout()
plt.savefig(f"{FIG}/optical_itslive_split.png", dpi=110)
