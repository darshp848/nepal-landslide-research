"""Registered precursor tests B (hours, weeks) on NK.KKN. Writes precursor_hours.csv, precursor_weeks.csv and control values."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s5_run_detector import FEAT
import glob, pandas as pd
from scipy.stats import spearmanr
BANDS = {"b01": "0.1-1", "b1": "1-5", "b5": "5-10", "b10": "10-20"}
def year(key, y):
    fs = [f for f in sorted(glob.glob(f"{FEAT}/{key}/*.86400.npz")) if f.split(".")[-3][:4] == str(y)]
    t0 = T(f"{y}-01-01").timestamp; n = 366 * 8640; o = {b: np.full(n, np.nan) for b in BANDS}; ev = []
    for f in fs:
        w = np.load(f); i = int(round((float(w["t0"]) - t0) / 10))
        for b in BANDS:
            if b in w: v = np.where(w["g10"], np.nan, w[b]); o[b][i:i + len(v)] = v[: n - i]
        ev.append(np.c_[w["ev"][:, 0] + float(w["t0"]), w["ev"][:, 1:]])
    o["t0"] = t0; o["ev"] = np.concatenate(ev); return o
def seg(o, b, a, c):
    i, j = int((a - o["t0"]) / 10), int((c - o["t0"]) / 10); return o[b][max(i, 0):j]
def med(o, b, a, c, need=.8):
    v = seg(o, b, a, c); return np.nanmedian(v) if len(v) and np.isfinite(v).mean() >= need else np.nan
def nev(o, a, c):
    return np.sum((o["ev"][:, 0] >= a) & (o["ev"][:, 0] < c)) if np.isfinite(seg(o, "b1", a, c)).mean() >= .8 else np.nan
def m10(o, b, a, c):
    v = seg(o, b, a, c); k = len(v) // 60; return np.nanmedian(v[: k * 60].reshape(k, 60), 1)
def hours(o, t):
    e = t - 60; r = {}; D = 86400
    for h in (1, 3, 6):
        for b in BANDS:
            ref = [med(o, b, e - d * D - h * 3600, e - d * D) for d in range(1, 8)]
            r[f"level {BANDS[b]} Hz, last {h} h"] = med(o, b, e - h * 3600, e) / np.nanmedian(ref) if np.isfinite(ref).sum() >= 5 else np.nan
    for h in (1, 3, 6, 24):
        ref = [nev(o, e - d * D - h * 3600, e - d * D) for d in range(1, 8)]
        r[f"event count, last {h} h"] = (nev(o, e - h * 3600, e) + .5) / (np.nanmean(ref) + .5) if np.isfinite(ref).sum() >= 5 else np.nan
    r["tremor: peak 10-min level 1-5 Hz, last 6 h"] = np.nanmax(m10(o, "b1", e - 21600, e)) / med(o, "b1", e - D, e)
    for b in ("b1", "b5"):
        v = m10(o, b, e - 10800, e); r[f"trend {BANDS[b]} Hz, last 3 h"] = spearmanr(np.arange(len(v)), v)[0] if np.isfinite(v).all() else np.nan
    return r
def weeks(o, t):
    D = 86400; d0 = t - t % D; nl, nc = {b: [] for b in BANDS}, []
    for d in range(-40, 0):
        a = d0 + d * D + 16 * 3600
        for b in BANDS: nl[b].append(med(o, b, a, a + 21600))
        nc.append(nev(o, a, a + 21600))
    r = {}
    for k, w in (("20 d", slice(20, 40)), ("7 d", slice(33, 40))):
        ref = slice(0, 20) if k == "20 d" else slice(13, 33)
        for b in BANDS:
            x, y = np.array(nl[b][w]), np.array(nl[b][ref]); ok = np.isfinite(x).mean() >= .8 and np.isfinite(y).mean() >= .8
            r[f"level {BANDS[b]} Hz, last {k}"] = np.nanmedian(x) / np.nanmedian(y) if ok else np.nan
        x, y = np.array(nc[w]), np.array(nc[ref]); ok = np.isfinite(x).mean() >= .8 and np.isfinite(y).mean() >= .8
        r[f"event count, last {k}"] = (np.nanmean(x) + .5) / (np.nanmean(y) + .5) if ok else np.nan
    return r
def run(key, fn, years, skip, tod=10330, extra_hours=None):
    rows = []
    for y in years:
        o = year(key, y); ds = np.flatnonzero(np.isfinite(o["b1"]).reshape(-1, 8640).mean(1) > .5)
        for d in range(ds[0], ds[-1] + 1):
            t = o["t0"] + d * 86400 + tod; day = T(t).isoformat()[:10]
            if day != "2026-08-26" and skip(day): continue
            with warnings.catch_warnings(): warnings.simplefilter("ignore"); rows.append(dict(day=day, **fn(o, t)))
    return pd.DataFrame(rows).set_index("day")
def score(C, target="2026-08-26"):
    """one-sided p of the target and of every control against the other controls"""
    x = C.loc[target]; c = C.drop(target); c = c[c.notna().mean(1) > .5]; out = []; P = pd.DataFrame(index=c.index)
    for k in C.columns:
        v = c[k].dropna(); out.append(dict(test=k, value=x[k], control_median=v.median(), control_p95=v.quantile(.95), control_max=v.max(), n_controls=len(v), n_at_least=int((v >= x[k]).sum()), p=(1 + (v >= x[k]).sum()) / (1 + len(v)) if np.isfinite(x[k]) else np.nan))
        P[k] = v.rank(ascending=False, method="max") / len(v)      # leave-in rank: share of controls at least as high
    return pd.DataFrame(out), P
Y = (2020, 2021, 2022, 2023, 2024, 2026)
if __name__ == "__main__":
    H = run("NK.KKN", hours, Y, lambda d: "2026-08-27" <= d <= "2026-09-02"); H.to_csv(CACHE + "/hours_controls.csv")
    W = run("NK.KKN", weeks, Y, lambda d: "2026-08-27" <= d <= "2026-10-06"); W.to_csv(CACHE + "/weeks_controls.csv")
    for nm, C in (("hours", H), ("weeks", W)):
        S_, P = score(C); S_.to_csv(f"precursor_{nm}.csv", index=False); print(S_.round(3).to_string())
        print(nm, "controls", len(P), "by year", P.index.str[:4].value_counts().sort_index().to_dict(), "| share of controls with >=1 test p<0.01:", round((P < .01).any(axis=1).mean(), 3), "p<0.05:", round((P < .05).any(axis=1).mean(), 3))
