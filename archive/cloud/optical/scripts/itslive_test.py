"""T1 statistics from itslive.npz. Years are fractional from mid_date (days since 1970)."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from scipy.stats import theilslopes
z = np.load(f"{ol.DATA}/itslive.npz"); yr = 1970 + z["mid"] / 365.2425; dt = z["dt"].astype("f8")
mask = lambda a: np.where(a == -32767, np.nan, a).astype("f4")
ok = (dt >= 60) & (dt <= 400); YEARS = np.arange(2014, 2026)
END = yr[ok & (z["gvx"] != -32767).any((1, 2, 3))].max()


def annual(vx, vy, lo, hi, nmin=20):
    s = ok & (yr >= lo) & (yr < hi); c = np.isfinite(vx[s]).sum(0) >= nmin
    with np.errstate(all="ignore"): a, b = np.nanmedian(vx[s], 0), np.nanmedian(vy[s], 0)
    return np.where(c, np.hypot(a, b), np.nan)


def series(vx, vy, top=None):
    long = annual(vx, vy, 2017, 2100); pick = np.argsort(-np.nan_to_num(long))[:top] if top else np.arange(vx.shape[1])
    v = np.array([np.nanmean(annual(vx, vy, y, y + 1)[pick]) if np.isfinite(annual(vx, vy, y, y + 1)[pick]).any() else np.nan for y in YEARS])
    last = np.nanmean(annual(vx, vy, END - 1, 2100)[pick]); return v, last, np.nanmean(long[pick])


def stats(v, last):
    m = (YEARS >= 2017) & np.isfinite(v) & (YEARS + 1 <= END + .25); t = theilslopes(v[m], YEARS[m]) if m.sum() >= 5 else (np.nan,) * 4
    return t[0], t[2], t[3], last - np.nanmedian(v[(YEARS >= 2017) & (YEARS < 2024)])


rank = lambda a: f"{int((a[1:][np.isfinite(a[1:])] > a[0]).sum()) + 1} of {int(np.isfinite(a).sum())}"
if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    iso = lambda d: str(np.datetime64("1970-01-01") + np.timedelta64(int(d), "D"))
    print("last pair midpoint in cube", iso(z["mid"].max()), "; last midpoint, 60-400 d pairs with data here", iso((END - 1970) * 365.2425), "; latest second image", iso((z["mid"] + dt / 2)[ok | True].max()))
    G = [series(mask(z["gvx"][:, k]).reshape(len(yr), 25), mask(z["gvy"][:, k]).reshape(len(yr), 25), 5) for k in range(31)]
    R = []
    for k in range(31):
        with np.errstate(all="ignore"): a, b = np.nanmedian(mask(z["rvx"][:, k]).reshape(len(yr), 9), 1), np.nanmedian(mask(z["rvy"][:, k]).reshape(len(yr), 9), 1)
        R.append(series(a[:, None], b[:, None]))
    rows = []
    for kind, S, meta in (("glacier", G, z["pg"]), ("rock", R, z["pr"])):
        q = np.array([stats(v, l) for v, l, _ in S]); lo = np.array([s[2] for s in S]); rel = q[:, [0, 3]] / lo[:, None] * 100
        v0, l0, m0 = S[0]; print("\n==", kind, "target long-term", round(m0, 1), "m/yr; series", dict(zip(YEARS.tolist(), np.round(v0, 1))), "last 12 mo", round(l0, 1))
        print("speed rank", rank(lo), "controls 5/50/95", np.nanpercentile(lo[1:], [5, 50, 95]).round(1))
        print("trend", q[0, :3].round(2), "m/yr per yr, rank", rank(q[:, 0]), "controls 5/50/95", np.nanpercentile(q[1:, 0], [5, 50, 95]).round(2), "| relative %/yr", rel[0, 0].round(1), rank(rel[:, 0]))
        print("last-year change", q[0, 3].round(2), "rank", rank(q[:, 3]), "controls", np.nanpercentile(q[1:, 3], [5, 50, 95]).round(2), "| relative %", rel[0, 1].round(1), rank(rel[:, 1]))
        res = np.array([s[0] for s in S[1:]])[:, YEARS >= 2017]; print("patch-year scatter of controls", round(1.4826 * np.nanmedian(abs(res - np.nanmedian(res, 1)[:, None])), 2))
        for k in range(31):
            rows.append(dict(kind=kind, patch="TARGET" if k == 0 else f"C{k:02d}", x=meta[k][0], y=meta[k][1], elev=round(meta[k][2]), slope=round(meta[k][3], 1), glacier_frac=round(meta[k][4], 2), speed_since_2017=round(lo[k], 2),
                             trend=round(q[k, 0], 3), trend_lo=round(q[k, 1], 3), trend_hi=round(q[k, 2], 3), last_change=round(q[k, 3], 2), last12=round(S[k][1], 2), **{f"v{y}": round(v, 2) for y, v in zip(YEARS, S[k][0])}))
    pd.DataFrame(rows).to_csv(f"{ol.OUT}/optical_itslive_speeds.csv", index=False)
