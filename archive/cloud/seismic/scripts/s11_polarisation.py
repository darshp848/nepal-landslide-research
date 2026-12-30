"""Exploratory: back-azimuth of the P wave at EVN (three components), to choose between the slope (286 deg) and the mirror source (243 deg)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from scipy.signal import butter, sosfiltfilt
E = (27.958651, 86.811653)
print("expected back-azimuth: slope %.0f, mirror %.0f" % (gps2dist_azimuth(*E, LAT, LON)[1], gps2dist_azimuth(*E, 27.44, 85.67)[1]))
def get(a, b):
    st, m = stream("IO", "EVN", "", "HH?", a, b); st = st.select(sampling_rate=100.0); st.merge(fill_value=None); return st
def baz(st, t, w, lo, hi):
    X = []
    for c in "ZNE":
        tr = st.select(component=c)[0].slice(t - 40, t + 40); d = tr.data
        if np.ma.is_masked(d): 
            i0 = int((t - 2 - tr.stats.starttime) * 100); 
            if np.ma.getmaskarray(d)[i0:i0 + int(w * 100) + 400].any(): return None
            d = np.ma.filled(d, np.ma.median(d))
        d = d.astype("f8") - np.median(d); X.append((tr.stats.starttime, sosfiltfilt(butter(3, [lo, hi], "band", fs=100, output="sos"), d)))
    s = max(x[0] for x in X); n = int(w * 100); Y = np.array([x[1][int(round((t - x[0]) * 100)):][:n] for x in X])
    C = Y @ Y.T; v, V = np.linalg.eigh(C); u = V[:, -1]; u = u * np.sign(u[0]) if u[0] else u   # P up on Z: horizontal points away from source
    b = np.degrees(np.arctan2(u[2], u[1])) % 360; return (b + 180) % 360, 1 - (v[0] + v[1]) / (2 * v[2]), np.degrees(np.arccos(abs(u[0])))
if __name__ == "__main__":
    st = get("2026-08-26T00:50:00", "2026-08-26T02:52:00"); print([(x.id[-3:], str(x.stats.starttime)[11:19], str(x.stats.endtime)[11:19]) for x in st])
    s2 = get("2026-08-26T02:20:00", "2026-08-26T06:40:00")
    for lab, S_, t in (("01:02:31", st, "01:02:34.5"), ("01:04:41", st, "01:04:44.9"), ("02:35:31", st, "02:35:34.5"), ("collapse", s2, "02:52:35"), ("collapse burst", s2, "02:53:07")):
        t = T("2026-08-26T" + t); r = []
        for d in (-.4, 0, .4, .8):
            for w in (1., 2., 3.):
                for lo, hi in ((1, 4), (2, 8)):
                    q = baz(S_, t + d, w, lo, hi)
                    if q: r.append(q)
        if not r: print(lab, "gap"); continue
        r = np.array(r); a = np.radians(r[:, 0]); R = np.hypot(np.cos(a).mean(), np.sin(a).mean()); print(lab, "circular mean back-azimuth %.0f, spread %.0f deg, rectilinearity %.2f, incidence %.0f, n %d" % (np.degrees(np.arctan2(np.sin(a).mean(), np.cos(a).mean())) % 360, np.degrees(np.sqrt(-2 * np.log(R))), r[:, 1].mean(), r[:, 2].mean(), len(r)), np.round(r[:, 0]).astype(int))
