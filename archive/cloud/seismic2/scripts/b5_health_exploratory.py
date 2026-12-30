"""EXPLORATORY, thought of after the veto test failed: ignore KKN while its trailing 30-min median 1-5 Hz noise is above 5 times the station's 2020-2023 median. Not a pass."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b1_run_collapse import *
X = pd.read_csv("b3_alarms_with_veto.csv"); med = []; H = {}
for y, t0, o, b1, b2 in years():
    ok = ~o["bad"] & np.isfinite(b1) & np.isfinite(b2)
    if y <= 2023: med.append(np.nanmedian(b2[ok]))
    H[y] = (t0, ok, b2)
ref = np.median(med); print("normal 1-5 Hz noise nm/s", round(ref * 1e9, 1)); rows = []; us = {}
for y, (t0, ok, b2) in H.items():
    n = len(ok); day = ((t0 + np.arange(n)) // 86400).astype(int); un = np.isin(day, [d for d in np.unique(day) if not seen(d * 86400)]); us[y] = ((ok & un).sum() / 86400, (ok & un & (b2 <= 5 * ref)).sum() / 86400)
X["healthy"] = [bool(H[y][2][int(T(a).timestamp - H[y][0])] <= 5 * ref) for y, a in zip(X.year, X.onset_utc)]
for nm, ys in (("2024-2025", (2024, 2025)), ("2026 unseen", (2026,)), ("2020-2026", range(2020, 2027))):
    d = sum(us[y][1] for y in ys if y in us)
    for rn in RL: k = int((X.year.isin(ys) & X.unseen & ~X.real_slide & (X.rule == rn) & X.kept & X.healthy).sum()); rows.append(dict(period=nm, rule=rn, days_all=round(sum(us[y][0] for y in ys if y in us), 1), days_healthy=round(d, 1), false_alarms=k, per_30d=round(30 * k / d, 2), ci95_low=round(ci(k, d)[0], 2), ci95_high=round(ci(k, d)[1], 2)))
R = pd.DataFrame(rows); R.to_csv("b5_health_check_exploratory.csv", index=False); print(R.to_string()); print(X[X.real_slide & ~X.unseen][["rule", "alarm_utc", "kept", "healthy"]].to_string())
