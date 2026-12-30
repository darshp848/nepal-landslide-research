"""A1 counting: alerts, usable days, exact interval, causes; A4 merged variant."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b1_run_collapse import *
from a2_other_slopes import alerts
import pickle
R = pickle.load(open(CACHE + "/s2_a1.pkl", "rb")); err = [d for d, r in R.items() if isinstance(r[1], str)]
def merged(t, gap=90):
    k = []
    for x in np.sort(t):
        if not k or x - prev >= gap: k.append(x)
        prev = k[-1]
    return np.array(k)
def run(V, merge=False, col=2):
    ev = np.array([T(r[0]).timestamp + e[0] for r in V for e in r[col] if e[1] >= 3]); ev = np.sort(ev); ev = merged(ev) if merge else ev
    return ev, np.array(alerts(ev))
V = [R[d][1] for d in sorted(R) if d not in err]; D = np.array([r[1].sum() / 24 for r in V]); Y = np.array([r[0][:4] for r in V]); u = D.sum()
rows = []
for nm, m, c in (("rule as fixed", False, 2), ("repeats merged (<90 s)", True, 2), ("control: delay reversed", False, 3)):
    ev, al = run(V, m, c); k = len(al); lo, hi = ci(k, u); rows.append(dict(test=nm, years="all", files_read=len(V), usable_days=round(u, 1), strong_events=len(ev), alerts=k, per_30_days=round(30 * k / u, 2), ci95_low=round(lo, 2), ci95_high=round(hi, 2)))
    for y in np.unique(Y):
        q = D[Y == y].sum(); kk = sum(T(a).strftime("%Y") == y for a in al)
        if q: lo, hi = ci(kk, q); rows.append(dict(test=nm, years=y, files_read=int((Y == y).sum()), usable_days=round(q, 1), strong_events=sum(T(a).strftime("%Y") == y for a in ev), alerts=kk, per_30_days=round(30 * kk / q, 2), ci95_low=round(lo, 2), ci95_high=round(hi, 2)))
C = pd.DataFrame(rows); C.to_csv("a1_alert_counts.csv", index=False); print("errors", err); print(C.to_string())
ev, al = run(V); eS = [(T(r[0]).timestamp + e[0], e[1], e[3]) for r in V for e in r[2] if e[1] >= 3]; I = pd.read_csv("isc_events_near_slope.csv"); out = []
from obspy.geodetics import gps2dist_azimuth as gd
for t in al:
    w = [e for e in eS if t - 7200 < e[0] <= t]; q = CAT[(CAT.ts > t - 86400) & (CAT.ts <= t) & (((CAT.deg <= 10) & (CAT.mag >= 4)) | (CAT.mag >= 6))]
    near = CAT[(CAT.ts > t - 86400) & (CAT.ts <= t) & (CAT.deg <= 3)]
    b = q.assign(s=q.mag - 1.66 * np.log10(q.deg.clip(.3))).sort_values("s").iloc[-1] if len(q) else None; n24 = sum(t - 86400 < e[0] <= t for e in eS); a24 = sum(t < e[0] <= t + 86400 for e in eS)
    out.append(dict(alert_utc=str(T(t))[:19], events_in_2h=len(w), first_event=str(T(w[0][0]))[11:19], median_gap_s=round(np.median(np.diff([e[0] for e in w]))), max_score=round(max(e[1] for e in w), 1), strong_events_24h_before=n24, strong_events_24h_after=a24, n_quakes_checked=len(q),
        largest_quake="" if b is None else f"M{b.mag} {b.deg:.1f} deg, {(t - b.ts) / 3600:.1f} h before ({b.place})", n_M3_within_3deg_24h=len(near), nearest="" if not len(near) else f"M{near.sort_values('deg').iloc[0].mag} {near.sort_values('deg').iloc[0].deg:.2f} deg, {(t - near.sort_values('deg').iloc[0].ts) / 3600:.1f} h before"))
A = pd.DataFrame(out); A.to_csv("a1_alerts.csv", index=False); print(A.to_string())
