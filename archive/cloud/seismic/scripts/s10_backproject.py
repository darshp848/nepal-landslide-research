"""Exploratory: where do the final-hours events come from? Envelope back-projection with every station that recorded, S speed 3.47 km/s.
KKN, EVN and R3B1E lie almost on one line, so their picks alone allow a mirror source south of the line; the other stations break that tie."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s4_features import load
import pandas as pd, glob
from scipy.signal import butter, sosfiltfilt
SE = pd.read_csv("stations_event_day.csv").set_index("sta")
TS = {"01:02:31": -1.5, "01:04:41": -1.0, "02:01:43": -1.0, "02:30:06": -1.0, "02:35:31": -1.2}   # KKN S arrival relative to the label
ST = ["KKN", "EVN", "R3B1E", "R2C6D", "RF015", "RE497", "R02C2", "S8618", "RE2F2", "R0F23", "KTNP2", "KNSET"]
def seg(sta, t):
    r = SE.loc[sta]
    for f in sorted(glob.glob(f"{CACHE}/{r.net}.{sta}/*2026082[56]T*.mseed"), key=os.path.getsize, reverse=True):
        a = T(f.split(".")[-3]); b = a + int(f.split(".")[-2])
        if a <= t - 300 and t + 80 <= b and os.path.getsize(f):
            st = read(f, starttime=t - 300, endtime=t + 80); return st
    return None
Z = {}
for h, o in TS.items():
    t = T("2026-08-26T" + h) + o
    for s in ST:
        st = seg(s, t)
        if st is None or not len(st): continue
        sr = st[0].stats.sampling_rate; st = Stream([x for x in st if x.stats.sampling_rate == sr])
        for x in st: x.data = x.data.astype("f8") - np.median(x.data)
        st.merge(fill_value=0); x = st[0]
        if x.stats.npts < 350 * sr: continue
        y = sosfiltfilt(butter(4, [2, 8], "band", fs=sr, output="sos"), x.data); k = int(sr / 2); m = len(y) // k; e = np.sqrt((y[: m * k].reshape(m, k) ** 2).mean(1))
        l = np.log(pd.Series(e).rolling(6, center=True, min_periods=1).mean().values + 1e-12); tt = (x.stats.starttime - t) + (np.arange(m) + .5) * k / sr; n = tt < -40
        Z[h, s] = (tt, (l - np.median(l[n])) / (np.std(l[n]) + .05))
def zat(h, s, lag, w=2.):
    if (h, s) not in Z: return np.nan
    tt, z = Z[h, s]; i = np.abs(tt - lag) <= w; return min(z[i].max(), 6) if i.any() else np.nan
D = lambda la, lo, s: gps2dist_azimuth(la, lo, SE.loc[s].lat, SE.loc[s].lon)[0] / 1e3
rows = []
for nm, la, lo in (("slope", LAT, LON), ("mirror", 27.44, 85.67)):
    dk = D(la, lo, "KKN")
    for s in ST: rows.append(dict(source=nm, sta=s, dist_km=round(D(la, lo, s), 1), s_lag=round((D(la, lo, s) - dk) / 3.47, 1), **{h: round(zat(h, s, (D(la, lo, s) - dk) / 3.47), 1) for h in TS}))
T1 = pd.DataFrame(rows); print(T1.to_string())
la, lo = np.arange(27.2, 29.0, .04), np.arange(84.6, 86.6, .04); M = np.zeros((len(la), len(lo)))
for i, a in enumerate(la):
    for j, b in enumerate(lo):
        d = {s: D(a, b, s) for s in ST}; M[i, j] = np.nanmean([zat(h, s, (d[s] - d["KKN"]) / 3.47) for h in TS for s in ST if s != "KKN"])
i, j = np.unravel_index(M.argmax(), M.shape); d, az, _ = gps2dist_azimuth(LAT, LON, la[i], lo[j])
v = lambda a, b: M[np.abs(la - a).argmin(), np.abs(lo - b).argmin()]
print(f"best {la[i]:.2f} {lo[j]:.2f}, {d/1e3:.0f} km from slope (az {az:.0f}), score {M.max():.2f}; at slope {v(LAT, LON):.2f}; at mirror {v(27.44, 85.67):.2f}; map median {np.median(M):.2f}, sd {M.std():.2f}")
np.savez(CACHE + "/backproj.npz", M=M, la=la, lo=lo); print("within 95% of best: farthest", max(gps2dist_azimuth(LAT, LON, la[a], lo[b])[0] / 1e3 for a, b in np.argwhere(M > .95 * M.max())))
