"""A3, second part: the nine final-hours events against catalogued small earthquakes within 0.5 deg of the slope, and strong events before and after the collapse."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a3_same_source import *
from obspy.geodetics import gps2dist_azimuth as gd
SLOPE = (28.288, 85.527)
def amp(s, d, t):
    w = wave(s, d, t, -6, 14); n = wave(s, d, t, -70, -40)
    return (np.nan, np.nan) if w is None or n is None else (np.abs(w).max(), np.abs(w).max() / (np.std(n) + 1e-30))
R = pickle.load(open(CACHE + "/e1.pkl", "rb")); ev = [(r[0], e[0], e[2], e[1]) for r in R for e in r[2] if e[1] >= 3]
nine = [e for e in ev if e[0] == "20260826" and e[1] < 10270]; rows = []
for e in nine: a, b = amp("KKN", e[0], e[1]), amp("EVN", e[0], e[1] + e[2]); rows.append(dict(kind="final hours", time=str(T(e[0]) + e[1])[:19], lat="", lon="", mag="", km_from_slope="", lag_s=e[2], amp_KKN=a[0], amp_EVN=b[0], centroid_KKN=spec("KKN", e[0], e[1]), centroid_EVN=spec("EVN", e[0], e[1] + e[2]), cc_max_KKN="", cc_max_EVN=""))
I = pd.read_csv("isc_events_near_slope.csv")
for _, q in I.iterrows():
    if q.Time.startswith("2026-08-26"): continue
    t = T(q.Time); d = t.strftime("%Y%m%d"); dk = gd(q.Latitude, q.Longitude, 27.8, 85.279)[0] / 1e3; de = gd(q.Latitude, q.Longitude, 27.958651, 86.811653)[0] / 1e3
    r = dict(kind="catalogue", time=q.Time[:19], lat=q.Latitude, lon=q.Longitude, mag=f"{q.MagType}{q.Magnitude}", km_from_slope=round(gd(q.Latitude, q.Longitude, *SLOPE)[0] / 1e3, 1), lag_s=(de - dk) / 3.3)
    for s, D_, k in (("KKN", dk, "KKN"), ("EVN", de, "EVN")):
        try:
            ts = t - T(d) + D_ / 3.4; w = wave(s, d, ts, -8, 14)            # S arrival: largest 2-8 Hz 1-s energy near the predicted time
            e = np.convolve(w ** 2, np.ones(25), "same"); tp = ts - 8 + e.argmax() / 25; a = amp(s, d, tp); r["amp_" + k], r["snr_" + k] = a; r["centroid_" + k] = spec(s, d, tp)
            c = []
            for n in nine: tn = n[1] + (n[2] if s == "EVN" else 0); v = wave(s, d, tp, -2, 6); u = wave(s, n[0], tn, -6, 10); c.append(cc(u, v))
            r["cc_max_" + k] = max(c); r["cc_med_" + k] = np.median(c); r["tS_" + k] = tp
        except Exception as x: r["note_" + k] = type(x).__name__
    if "tS_KKN" in r and "tS_EVN" in r: r["lag_measured_s"] = r["tS_EVN"] - r["tS_KKN"]
    rows.append(r)
D = pd.DataFrame(rows).drop(columns=["tS_KKN", "tS_EVN"], errors="ignore"); D.to_csv("nine_vs_catalogue.csv", index=False); print(D.to_string())
pre = [e for e in ev if e[0] < "20260826"]; post = [e for e in ev if e[0] > "20260826"]; h = {r[0]: r[1].sum() for r in R}; hp = sum(v for k, v in h.items() if k < "20260826"); ha = sum(v for k, v in h.items() if k > "20260826")
print("strong events per usable day: before", len(pre), round(24 * len(pre) / hp, 2), "after", len(post), round(24 * len(post) / ha, 2), "usable days", round(hp / 24, 1), round(ha / 24, 1))
