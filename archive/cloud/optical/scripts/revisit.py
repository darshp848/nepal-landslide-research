"""T5b: how often is the slope itself usable from June to September? Uses usable.csv (one row per acquisition)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
u = pd.read_csv(f"{ol.DATA}/usable.csv"); u["d"] = pd.to_datetime(u.t.str[:10]); u = u[(u.nodata < .05) & (u.d >= "2018-01-01")]
u.loc[u.d == "2016-08-31", "usable"] = False
rows, gaps, wait = [], [], []
for y in range(2018, 2027):
    a, b = pd.Timestamp(y, 6, 1), (pd.Timestamp(y, 9, 30) if y < 2026 else pd.Timestamp(2026, 8, 25)); s = u[(u.d >= a) & (u.d <= b)]; g = s[s.usable]
    r = dict(year=y, days=(b - a).days + 1, scenes=len(s), usable=len(g), usable_dates=g.d.nunique(), tile_cloud_lt20=int((s.cloud < 20).sum()))
    dd = np.sort(g.d.unique()); edge = np.r_[np.datetime64(a - pd.Timedelta(days=1)), dd, np.datetime64(b + pd.Timedelta(days=1))]; gp = np.diff(edge).astype("timedelta64[D]").astype(int); r["longest_blind_days"] = int(gp.max()); gaps += list(np.diff(dd).astype("timedelta64[D]").astype(int))
    for G, tol in ((5, 1), (10, 1), (15, 1), (30, 5)):
        pr = [(p, q) for o, z in g.groupby("orbit") for i, p in enumerate(z.d) for q in list(z.d)[i + 1:] if abs((q - p).days - G) <= tol]; r[f"pairs_{G}d"] = len(pr)
        ends = {q for _, q in pr}; r[f"share_days_{G}d"] = np.mean([any(0 <= (t - e).days < G for e in ends) for t in pd.date_range(a, b)])   # a pair of this gap ended within the last G days
    rows.append(r)
t = pd.DataFrame(rows); m = t.mean(numeric_only=True).round(2); t = pd.concat([t, pd.DataFrame([{**m.to_dict(), "year": "mean"}])]); t.to_csv(f"{ol.OUT}/optical_monsoon_revisit.csv", index=False, float_format="%.2f")
print(t.to_string()); print("gaps between usable dates: median", np.median(gaps), "mean", np.mean(gaps).round(1), "90th", np.percentile(gaps, 90), "max", max(gaps))
s = u[u.d.dt.month.isin([6, 7, 8, 9]) & (u.d < "2026-08-26")]; mo = s.groupby(s.d.dt.month).usable.agg(["mean", "sum", "count"]); print(mo.round(3).to_string()); print("all", s.usable.mean().round(3), s.usable.sum(), len(s))
rng = np.random.default_rng(0); yy = s.d.dt.year.values; v = s.usable.values; ys = np.unique(yy); bs = [np.concatenate([v[yy == k] for k in rng.choice(ys, len(ys))]).mean() for _ in range(2000)]; print("95% CI (resampling years)", np.percentile(bs, [2.5, 97.5]).round(3))
d = u[~u.d.dt.month.isin([6, 7, 8, 9])]; print("Oct-May usable share", d.usable.mean().round(2))
