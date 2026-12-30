"""C: alarm times on 26 Aug 2026, computed from the whole day exactly as in the frozen run (the old file used only 4 h, which moved the baseline used to fill gaps).
Registered = gaps filled with the daily median (frozen code). Bridged = gaps filled with a straight line (found after the test; rules unchanged)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
from s4_features import load, features, sens
from s5_run_detector import RULES
import detector, pandas as pd, glob
RL = dict(RULES); RL["120 s window (exploratory)"] = dict(A=20, B=3, R=-0.25, W=120); rows = []
for net, sta, ch, km in (("NK", "KKN", "BHZ", 59.3), ("NQ", "KTNP2", "HNZ", 67.2), ("NQ", "KNSET", "HNZ", 73.7), ("IO", "EVN", "HHZ", 131.4), ("IN", "SHL", "HHZ", 697.0)):
    f = glob.glob(f"{CACHE}/{net}.{sta}/*{ch}.20260826T000000.86400.mseed")[0]; t0, sr, x0 = load(f); b = np.isnan(x0); r = dict(station=f"{net}.{sta}", distance_km=km, gap_seconds_00_to_04=round(b[: int(4 * 3600 * sr)].sum() / sr, 1))
    for tag in ("registered", "gaps bridged by a line"):
        x = x0.copy()
        if tag != "registered": i = np.arange(len(x)); x[b] = np.interp(i[b], i[~b], x0[~b]); x -= np.median(x)
        if ch == "HNZ":
            from scipy.signal import butter, sosfilt
            c = np.isnan(x); y = np.where(c, np.nanmedian(x), x); y = np.cumsum(sosfilt(butter(2, .01, "high", fs=sr, output="sos"), y - y.mean())) / sr; y[c] = np.nan; x = y
        F = features(x, sr, sens(f"{net}.{sta}")); k = int(sr); n = len(F["sp"]); g = b[: n * k].reshape(n, k).any(1); bad = np.convolve(g.astype(float), np.ones(300), "full")[:n] > 0; bad[:300] = True
        bl, bs = detector.background(F["lp1"], bad), detector.background(F["sp"], bad); i0 = int(OT - t0)
        for rn, R in RL.items():
            a = [i - i0 for i in detector.detect(F["lp1"], F["sp"], bad, bl, bs, **R) if 0 <= i - i0 <= 600]; r[f"{rn}, {tag}: alarm s after 02:52:10"] = a[0] if a else "missed"
        if tag == "registered":
            for nm, v, q, th in (("SP 3x", F["sp"], bs, 3), ("SP 10x", F["sp"], bs, 10), ("LP 5x", F["lp1"], bl, 5), ("LP 20x", F["lp1"], bl, 20)):
                h = np.flatnonzero(v[i0:i0 + 600] >= th * q[i0]); r[f"{nm} noise, s"] = h[0] if len(h) else "never"
    rows.append(r)
D = pd.DataFrame(rows); D.to_csv(sys.argv[1], index=False); print(D.T.to_string())
