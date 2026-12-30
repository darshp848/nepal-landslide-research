"""B curve: threshold A swept 3-100; false alarms on unseen days against the volume caught in 50 % / 80 % of 400 injections of the scaled 26 Aug KKN signal. Each with and without the frozen high-frequency veto (k = 10)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b1_run_collapse import *
from b3_veto import measure
import multiprocessing as mp
AA = [3, 5, 7, 10, 14, 20, 30, 45, 70, 100]; VV = [.1, .2, .3, .5, .7, 1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100, 150, 200, 300, 500]
w = np.load(f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.20260826T000000.86400.npz") if "FEAT" in globals() else None
if w is None: from s5_run_detector import FEAT; w = np.load(f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.20260826T000000.86400.npz")
i0 = int(OT.timestamp - float(w["t0"])); L = 900; el, es = w["lp1"][i0:i0 + L].astype("f8"), w["sp"][i0:i0 + L].astype("f8")
SETS = {"healthy station, 2020-2023": lambda y, d: y <= 2023, "faulty station, unseen 2025-2026": lambda y, d: y >= 2025}
K10 = 10.
def b5(t0, t1):
    """10-s 5-10 Hz RMS blocks from the day features between two times"""
    P = []
    for d in sorted({T(t0).strftime("%Y%m%d"), T(t1).strftime("%Y%m%d")}):
        f = f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.{d}T000000.86400.npz"
        if os.path.exists(f): z = np.load(f); t = float(z["t0"]) + 10 * np.arange(len(z["b5"])); m = (t >= t0) & (t < t1); P.append(np.where(z["g10"][m], np.nan, z["b5"][m]))
    v = np.concatenate(P) if P else np.array([]); n = int((t1 - t0) // 10); return v[:n] if len(v) >= n else None
_e = b5(OT.timestamp - 300, OT.timestamp + 900); E5 = np.sqrt(np.maximum(_e[30:] ** 2 - np.median(_e[:30]) ** 2, 0))      # slide's own 5-10 Hz blocks from 02:52:10
rng = np.random.default_rng(5); AL = {}; FA = {(W, A): 0 for W in (60, 120) for A in AA}; days = 0; PK = {k: [] for k in SETS}
for y, t0, o, b1, b2 in years():
    n = len(b1); day = ((t0 + np.arange(n)) // 86400).astype(int); un = np.isin(day, [d for d in np.unique(day) if not seen(d * 86400)]); ok = ~o["bad"] & np.isfinite(b1) & np.isfinite(b2); days += (ok & un).sum() / 86400
    ls = CAT[CAT.type == "landslide"].ts.values
    for W, A in FA: AL.setdefault((W, A), []).extend((t0 + int(q[1]), t0 + int(q[0])) for q in detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, A, 3, -.25, W, details=True) if un[q[0]] and not ((t0 + q[0] - ls >= 0) & (t0 + q[0] - ls <= 600)).any())
    for W, A in FA: FA[W, A] += sum(bool(un[i]) and not ((t0 + i - ls >= 0) & (t0 + i - ls <= 600)).any() for i in detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, A, 3, -.25, W))
    for nm, f in SETS.items():
        if not f(y, 0): continue
        m = 0
        while m < 400:                                                       # 400 windows per year, thinned to 400 per set below
            k = int(rng.integers(4000, n - 2000))
            if un[k] and not o["bad"][k - 700:k + L].any() and np.isfinite(b1[k - 700:k + L]).all(): PK[nm].append(tuple(v[k - 700:k + L].astype("f8") for v in (o["lp1"], o["sp"], b1, b2)) + (t0 + k,)); m += 1
    print(y, "done", flush=True)
def _m(a): return measure(*a)
U = sorted({x for v in AL.values() for x in v}); print("alarms to measure", len(U), flush=True)
with mp.Pool(2) as p: HF = dict(zip(U, p.map(_m, U, chunksize=20)))
FV = {k: sum(not (HF[x] < K10) for x in v) for k, v in AL.items()}
rows = []; DT_ = []
for nm, P in PK.items():
    P = [P[i] for i in rng.choice(len(P), 400, replace=False)]; print(nm, "median LP noise nm/s", round(np.median([np.median(p[0]) for p in P]) * 1e9, 1), flush=True)
    N5 = [b5(p[4] - 400, p[4] + 300) for p in P]
    for W in (60, 120):
        for A in AA:
            det, dv = [], []
            for V in VV:
                h = hv = 0
                for (lp, sp, b1, b2, _), n5 in zip(P, N5):
                    l, s = lp.copy(), sp.copy(); l[700:] = np.hypot(l[700:], el * V / 100); s[700:] = np.hypot(s[700:], es * V / 100)
                    q = [x for x in detector.detect(l, s, np.zeros(len(l), bool), b1, b2, A, 3, -.25, W, details=True) if 700 <= x[0] <= 880]; h += bool(q)
                    if q and n5 is not None:
                        al, on = q[0][0] - 700, q[0][1] - 700; e = max(al, on + 40); j = np.arange(max(on // 10, -4), e // 10 + 1); r = np.hypot(n5[40 + j], np.where(j >= 0, E5[np.maximum(j, 0)], 0) * V / 100)
                        hv += np.nanmax(r) >= K10 * np.nanmedian(n5[max(40 + on // 10 - 31, 0): max(40 + on // 10 - 1, 5)])
                det.append(h / 400); dv.append(hv / 400)
            v = lambda q, det=det: next((round(float(np.exp(np.interp(q, [det[i - 1], det[i]], np.log([VV[i - 1], VV[i]])))), 2) if i else VV[0] for i in range(len(VV)) if det[i] >= q), np.nan)
            k = FA[W, A]; rows.append(dict(noise=nm, window_s=W, A=A, false_alarms=k, unseen_days=round(days, 1), false_per_30d=round(30 * k / days, 2), ci95_low=round(ci(k, days)[0], 2), ci95_high=round(ci(k, days)[1], 2), volume_50pct_Mm3=v(.5), volume_80pct_Mm3=v(.8), best_detection=max(det), detected_at_100Mm3=det[VV.index(100)],
                veto_false_alarms=FV[W, A], veto_false_per_30d=round(30 * FV[W, A] / days, 2), veto_ci95_low=round(ci(FV[W, A], days)[0], 2), veto_ci95_high=round(ci(FV[W, A], days)[1], 2), veto_volume_50pct_Mm3=v(.5, dv), veto_volume_80pct_Mm3=v(.8, dv), veto_best_detection=max(dv), veto_detected_at_100Mm3=dv[VV.index(100)]))
            DT_.append(dict(noise=nm, window_s=W, A=A, **{f"{x} Mm3": y for x, y in zip(VV, det)})); DT_.append(dict(noise=nm, window_s=W, A=A, veto=True, **{f"{x} Mm3": y for x, y in zip(VV, dv)}))
    pd.DataFrame(rows).to_csv("b4_curve.csv", index=False)
pd.DataFrame(DT_).to_csv("b4_detection_by_volume.csv", index=False); print(pd.DataFrame(rows).to_string()); print("DONE")
