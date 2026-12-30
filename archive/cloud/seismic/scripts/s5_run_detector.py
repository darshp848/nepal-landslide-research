"""Run the two frozen rules on the event, the 2026 background and the 2026 earthquakes. Writes detector_alarms.csv, detector_quakes_2026.csv."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import glob, pandas as pd, detector
from obspy.geodetics import locations2degrees
FEAT = CACHE.replace("/seis", "/feat")
RULES = {"primary": dict(A=20, B=3, R=-0.25, W=60), "sensitive": dict(A=5, B=3, R=-0.25, W=60)}
def fl(key, a, b):
    a, b = T(a), T(b); return [f for f in sorted(glob.glob(f"{FEAT}/{key}/*.86400.npz")) if a <= T(f.split(".")[-3]) < b]
def joined(files, ks=("lp1", "sp", "bad")):
    z = [np.load(f) for f in files]; t0 = float(z[0]["t0"]); n = int(float(z[-1]["t0"]) - t0) + len(z[-1]["sp"]) + 1
    o = {k: (np.ones(n, bool) if k == "bad" else np.full(n, np.nan)) for k in ks}
    for q in z:
        i = int(round(float(q["t0"]) - t0))
        for k in ks: v = q[k][: n - i]; o[k][i:i + len(v)] = v
        o["bad"][i:i + 300] = True
    return t0, o
SL = {"collapse": T("2026-08-26T02:52:10"), "second slide": T("2026-08-26T06:00:35"), "10 Oct slide": T("2026-10-10T22:38:58")}
if __name__ == "__main__":
    Q = pd.read_csv(CACHE + "/quakes.csv"); Q = Q[Q.type == "earthquake"]; qt = np.array([T(x).timestamp for x in Q.time])
    rows = []
    for key, la, lo in (("NK.KKN", 27.8, 85.279), ("IO.EVN", 27.9587, 86.8117)):
        t0, o = joined(fl(key, "2026-07-01", "2026-10-16")); b1 = detector.background(o["lp1"], o["bad"]); b2 = detector.background(o["sp"], o["bad"])
        ok = ~o["bad"] & np.isfinite(b1); print(key, "usable days", round(ok.sum() / 86400, 1))
        for s, t in SL.items():
            i = int(t.timestamp - t0)
            if i < len(ok) and np.isfinite(b1[i]):
                w = slice(i, i + 600); print(" ", s, "usable", round(ok[w].mean(), 2), "LP/bg max", round(np.nanmax(o["lp1"][w]) / b1[i], 1), "SP/bg max", round(np.nanmax(o["sp"][w]) / b2[i], 1),
                    "log10 ratio of peaks", round(np.log10(np.nanmax(o["lp1"][w]) / np.nanmax(o["sp"][w])), 2), "LP max m/s %.2e" % np.nanmax(o["lp1"][w]), "SP %.2e" % np.nanmax(o["sp"][w]))
            else: print(" ", s, "no data")
        for rn, R in RULES.items():
            for i, on, r, sn in detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, details=True, **R):
                t = T(t0 + int(i)); lab = [k for k, x in SL.items() if 0 <= t - x <= 600]; dt = t.timestamp - qt; m = (dt > 0) & (dt < 1200)
                q = Q[m].iloc[0] if m.any() else None
                rows.append(dict(station=key, rule=rn, alarm_utc=t.isoformat()[:19], onset_utc=T(t0 + int(on)).isoformat()[:19], log10_lp_sp=round(r, 2), lp_snr=round(sn, 1),
                    match=lab[0] if lab else (f"M{q.mag} {locations2degrees(la, lo, q.latitude, q.longitude):.1f} deg" if q is not None else ""), delay_s=round(t - SL[lab[0]], 0) if lab else ""))
    D = pd.DataFrame(rows); D.to_csv("detector_alarms.csv", index=False); print(D.to_string())
    out = []
    for _, q in Q[(Q.time >= "2026") & (Q.mag >= 4.5) & (Q.mag <= 6)].iterrows():
        f = f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.{(T(int(T(q.time).timestamp)) - 1200).strftime('%Y%m%dT%H%M%S')}.2700.npz"
        r = dict(time=q.time, lat=q.latitude, lon=q.longitude, depth=q.depth, mag=q.mag, deg=round(locations2degrees(27.8, 85.279, q.latitude, q.longitude), 2))
        if not os.path.exists(f): out.append(dict(r, usable=False)); continue
        w = np.load(f); i = int(T(q.time).timestamp - float(w["t0"])); o = {k: w[k].astype("f8") for k in ("lp1", "sp")}; bad = w["bad"].copy(); bad[:300] = True
        us = len(bad) > i + 900 and not bad[i - 200:i + 900].any()
        for rn, R in RULES.items():
            a = detector.detect(o["lp1"], o["sp"], bad, detector.background(o["lp1"], bad), detector.background(o["sp"], bad), **R); r["alarm_" + rn] = any(x > i for x in a)
        out.append(dict(r, usable=us))
    E = pd.DataFrame(out); E.to_csv("detector_quakes_2026.csv", index=False); u = E[E.usable == True]
    print("quakes 2026 M4.5-6:", len(E), "usable", len(u), "alarms primary", int(u.alarm_primary.sum()), "sensitive", int(u.alarm_sensitive.sum())); print(u[(u.alarm_primary == True) | (u.alarm_sensitive == True)].to_string())
