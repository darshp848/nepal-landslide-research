"""Post-hoc correction: EVN features with gaps bridged by a straight line instead of zeros (zeros put a step into the 20-50 s band). Rules unchanged."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import s4_features as S4, detector, glob, multiprocessing as mp
from s5_run_detector import RULES, SL
def f(fn):
    if not os.path.getsize(fn): return None
    t0, sr, x = S4.load(fn); b = np.isnan(x); i = np.arange(len(x)); y = x.copy(); y[b] = np.interp(i[b], i[~b], x[~b]); y -= np.median(y)
    F = S4.features(y, sr, S4.sens(os.path.basename(fn)[:6])); k = int(sr); n = len(F["sp"]); g = b[: n * k].reshape(n, k).any(1); bad = np.convolve(g.astype(float), np.ones(300), "full")[:n] > 0
    return float(t0.timestamp), F["lp1"].astype("f4"), F["sp"].astype("f4"), bad
if __name__ == "__main__":
    fs = sorted(glob.glob(f"{CACHE}/IO.EVN/*HHZ.20260[789]*.86400.mseed")); fs = [x for x in fs if "2026091" not in x or x.split(".")[-3] < "20260915"]
    with mp.Pool(2) as p: Z = [z for z in p.map(f, fs, chunksize=2) if z]
    t0 = Z[0][0]; n = int(Z[-1][0] - t0) + len(Z[-1][1]) + 1; lp, sp, bad = np.full(n, np.nan), np.full(n, np.nan), np.ones(n, bool)
    for a, l, s, b in Z: i = int(round(a - t0)); m = min(len(l), n - i); lp[i:i + m] = l[:m]; sp[i:i + m] = s[:m]; bad[i:i + m] = b[:m]; bad[i:i + 300] = True
    bl, bs = detector.background(lp, bad), detector.background(sp, bad); print("usable days", round((~bad).sum() / 86400, 1))
    for rn, R in RULES.items():
        a = [(T(t0 + int(x)).isoformat()[:19], round(float(r), 2)) for x, o, r, s in detector.detect(lp, sp, bad, bl, bs, details=True, **R)]; print(rn, len(a), a)
