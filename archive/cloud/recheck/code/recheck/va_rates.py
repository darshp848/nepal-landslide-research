"""recheck, item 1: false alarms per network and year from my reruns, day by day against the published table, and after an earthquake-list check of my own (USGS list, iasp91 P times).
usage: python va_rates.py RERUN.jsonl NEW.jsonl OUTDIR"""
import sys
from va_glue import *
from scipy.stats import chi2, poisson
from obspy.taup import TauPyModel
TP = TauPyModel("iasp91"); YR = 365.25 * 86400
N = {n["case"]: n for n in json.load(open(PKT + "/netalarm/networks.json"))}
def po(k, T): return (0. if k == 0 else chi2.ppf(.025, 2 * k) / 2 / T), chi2.ppf(.975, 2 * k + 2) / 2 / T
def listed(now, n, m):
    """largest listed quake of magnitude >= m whose first P reached the network centre between 60 min before and 90 s after the alarm"""
    b = http("https://earthquake.usgs.gov/fdsnws/event/1/query", dict(format="csv", starttime=str(U(now - 3600 - 1300))[:19], endtime=str(U(now + 120))[:19], minmagnitude=m)); q = pd.read_csv(io.BytesIO(b)) if b else pd.DataFrame(); best = None
    for e in q.itertuples():
        a = TP.get_travel_times(min(max(e.depth if e.depth == e.depth else 10, 0), 700), km(e.latitude, e.longitude, *n["centre"]) / 111.19, phase_list=["ttp"])
        if a and -90 <= now - (U(e.time).timestamp + a[0].time) <= 3600 and (best is None or e.mag > best[0]): best = (e.mag, e.place)
    return f"M{best[0]} {best[1]}" if best else None
def load(fn, lab):
    D, A = [], []
    for x in map(json.loads, open(fn)):
        D.append(dict(set=lab, case=x["case"], day=x["day"], live_h=round(x.get("live_s", 0) / 3600, 2), level1=len(x.get("level1", [])), stations=len(x["codes"]), failed=" ".join(x["fail"]), error=x.get("error", "")))
        for l in x.get("level1", []): A.append(dict(set=lab, case=x["case"], network=N[x["case"]]["place"], day=x["day"], issued=str(U(l["now"]))[:19], index=l["index"], n_lp=l["n_lp"], n_hf=l["n_hf"], M55=listed(l["now"], N[x["case"]], 5.5), M45=listed(l["now"], N[x["case"]], 4.5)))
    return D, A
D1, A1 = load(sys.argv[1], "rerun third"); D2, A2 = load(sys.argv[2], "new days") if os.path.exists(sys.argv[2]) else ([], []); D, A = pd.DataFrame(D1 + D2), pd.DataFrame(A1 + A2); OUT = sys.argv[3]
Q = pd.read_csv(PKT + "/netalarm/netalarm_quiet.csv"); F = pd.read_csv(PKT + "/netalarm/false_level1.csv"); F = F[F.all_stations]
m = D[D.set == "rerun third"].merge(Q, on=["case", "day"], suffixes=("", "_pub")); print("days compared", len(m), "| same number of alarms on", int((m.level1 == m.level1_pub).sum()), "| live hours differ by more than 0.1 on", int(((m.live_h - m.live_h_pub).abs() > .1).sum()), "| published alarms on these days", int(m.level1_pub.sum()), "mine", int(m.level1.sum()), "| errors", (m.error != "").sum(), "| days with a failed station", (m.failed != "").sum())
print(m[(m.level1 != m.level1_pub) | ((m.live_h - m.live_h_pub).abs() > .1)][["case", "day", "stations", "stations_with_data", "live_h", "live_h_pub", "level1", "level1_pub", "failed", "error"]].to_string())
a1 = A[A.set == "rerun third"]; p = F.merge(m[["case", "day"]], on=["case", "day"]); print("published issue times", sorted(p.issued_utc)); print("my issue times       ", sorted(a1.issued.str.replace("T", "T")))
R = []
def rate(lab, k, h, *e): T = h / 24 / 365.25; l, u = po(k, T); R.append(dict(what=lab, alarms=k, network_months=round(h / 24 / 30.44, 1), per_year=round(k / T, 1), lo=round(l, 1), hi=round(u, 1)))
for lab, d, a in [("published, all 550 days", None, None), ("published, on my third", None, None)] + [(s, D[D.set == s], A[A.set == s]) for s in D.set.unique()] + [("both of mine together", D, A)]:
    if d is None: q = Q if "550" in lab else m.rename(columns=dict(live_h="x", level1="y", live_h_pub="live_h", level1_pub="level1")); rate(lab, int(q.level1.sum()), q.live_h.sum()); continue
    rate(lab, len(a), d.live_h.sum()); rate(lab + ", after the M5.5 list", int(a.M55.isna().sum()), d.live_h.sum()); rate(lab + ", after a M4.5 list", int(a.M45.isna().sum()), d.live_h.sum())
nd = D[D.set == "new days"]
if len(nd): h = Q.live_h.sum() + nd.live_h.sum(); rate("published 550 + my new days", int(Q.level1.sum() + nd.level1.sum()), h); rate("published 550 + my new days, after the M5.5 list", int(F.quake_M55.isna().sum() + A[A.set == "new days"].M55.isna().sum()), h)
R = pd.DataFrame(R); print(R.to_string()); print(A.to_string()); R.to_csv(OUT + "/va_false_alarm_rates.csv", index=False); D.to_csv(OUT + "/va_quiet_days.csv", index=False); A.to_csv(OUT + "/va_false_alarms.csv", index=False)
# whole networks resampled, all days together
B = pd.concat([Q[["case", "live_h", "level1"]], nd[["case", "live_h", "level1"]]]).groupby("case").sum(); g = np.random.default_rng(1); i = g.integers(0, len(B), (10000, len(B))); r = B.level1.values[i].sum(1) / (B.live_h.values[i].sum(1) / 24 / 365.25); print("resampling whole networks:", np.percentile(r, [2.5, 97.5]).round(1))
