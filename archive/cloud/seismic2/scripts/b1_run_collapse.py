"""seismic2 B: unchanged collapse rules on every KKN day; alarms on unseen days are counted, causes looked up. Writes b1_alarms.csv, b1_counts.csv."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
from s5_run_detector import fl, joined, SL
import detector, pandas as pd
from scipy.stats import chi2
from obspy.taup import TauPyModel
from obspy.geodetics import locations2degrees
RL = {"sensitive": dict(A=5, B=3, R=-0.25, W=60), "window120": dict(A=20, B=3, R=-0.25, W=120)}
def seen(t):
    s = T(t).strftime("%Y%m%d"); return s[:4] in ("2021", "2022", "2026") and "0525" <= s[4:] <= "1015"
def ci(k, d, per=30): return (chi2.ppf(.025, 2 * k) / 2 if k else 0) * per / d, chi2.ppf(.975, 2 * k + 2) / 2 * per / d
_W = pd.read_csv(CACHE + "/world55.csv"); _R = pd.read_csv(CACHE + "/regional3.csv"); _Q = pd.read_csv(CACHE + "/quakes.csv")
CAT = pd.concat([_W, _R, _Q]).drop_duplicates("id"); CAT["ts"] = [T(x).timestamp for x in CAT.time]; CAT["deg"] = locations2degrees(27.8, 85.279, CAT.latitude.values, CAT.longitude.values); CAT = CAT.sort_values("ts").reset_index(drop=True)
_M = TauPyModel("iasp91")
def cause(t, on):
    """most likely catalogued earthquake whose waves are at KKN at onset `on`: P (minus 30 s) to 2.8 km/s surface waves plus 10 min"""
    q = CAT[(CAT.ts < on + 30) & (CAT.ts > on - 9000)]; best = None
    for _, e in q.iterrows():
        if on > e.ts + e.deg * 111.2 / 2.8 + 600: continue
        p = _M.get_travel_times(max(e.depth, 0) if e.depth == e.depth else 10, e.deg); tp = e.ts + p[0].time if p else e.ts
        if on < tp - 30: continue
        s = e.mag - 1.66 * np.log10(max(e.deg, .3)) + (1 if e.deg < 1 else 0)
        if best is None or s > best[0]: best = (s, e, on - tp)
    if best is None or best[0] < 2.5: return dict(cause="no catalogued source", mag="", deg="", event="", after_P_s="")
    e = best[1]; k = "landslide" if e.type == "landslide" else "distant earthquake" if e.deg > 10 else "regional earthquake"
    return dict(cause=k, mag=e.mag, deg=round(e.deg, 1), event=e.id, after_P_s=round(best[2]))
def years():
    for y in range(2020, 2027):
        f = fl("NK.KKN", f"{y}-01-01", f"{y+1}-01-01")
        if not f: continue
        c = f"{CACHE}/s2_year_{y}_{len(f)}.npz"                               # backgrounds are slow: keep them per year and file count
        if os.path.exists(c): z = np.load(c); yield y, float(z["t0"]), {k: z[k] for k in ("lp1", "sp", "bad")}, z["b1"], z["b2"]; continue
        t0, o = joined(f, ("lp1", "sp", "bad")); b1, b2 = detector.background(o["lp1"], o["bad"]), detector.background(o["sp"], o["bad"])
        np.savez(c, t0=t0, b1=b1, b2=b2, **o); yield y, t0, o, b1, b2
if __name__ == "__main__":
    A, C = [], []
    TW = [T(x).timestamp for x in _Q[(_Q.mag >= 4.5) & (_Q.time >= "2020") & (_Q.time < "2026")].time]; TW = np.array(TW)
    for y, t0, o, b1, b2 in years():
        n = len(b1); day = ((t0 + np.arange(n)) // 86400).astype(int); s = {d: seen(d * 86400) for d in np.unique(day)}; un = np.array([not s[d] for d in day]); ok = ~o["bad"] & np.isfinite(b1) & np.isfinite(b2)
        r = dict(year=y, usable_days_all=round(ok.sum() / 86400, 2), usable_days_unseen=round((ok & un).sum() / 86400, 2), lp_noise_nm_s=round(np.nanmedian(np.where(ok, o["lp1"], np.nan)) * 1e9, 1))
        for rn, R in RL.items():
            for i, on, rr, sn in detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, details=True, **R):
                t = t0 + int(i); q = CAT[(CAT.type == "landslide") & (CAT.ts > t - 600) & (CAT.ts <= t)]
                sl = [k for k, x in SL.items() if 0 <= t - x.timestamp <= 600]
                A.append(dict(rule=rn, year=y, unseen=bool(un[i]), alarm_utc=str(T(t))[:19], onset_utc=str(T(t0 + int(on)))[:19], log10_lp_sp=round(float(rr), 2), lp_snr=round(float(sn), 1), in_tuning_window=bool(((t - TW > -1200) & (t - TW < 1500)).any()), real_slide=bool(sl or len(q)), **cause(t, t0 + int(on))))
        C.append(r)
    A = pd.DataFrame(A); C = pd.DataFrame(C); A.to_csv("b1_alarms.csv", index=False)
    for rn in RL: C[rn + "_false_unseen"] = [int(((A.rule == rn) & (A.year == y) & A.unseen & ~A.real_slide).sum()) for y in C.year]
    C.to_csv("b1_counts.csv", index=False); print(C.to_string()); d = C.usable_days_unseen.sum()
    for rn in RL: k = C[rn + "_false_unseen"].sum(); u = A[(A.rule == rn) & A.unseen & ~A.real_slide]; print(rn, "false", k, "days", round(d, 1), "per 30 d", round(30 * k / d, 2), "95%", np.round(ci(k, d), 2), "in tuning windows", int(u.in_tuning_window.sum()), u.cause.value_counts().to_dict())
