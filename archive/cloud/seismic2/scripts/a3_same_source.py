"""A3: are the final-hours events one source? Pair correlations, S-P times, frequency content; against other strong events, known earthquakes and events after the collapse."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
from s4_features import load
import pickle, pandas as pd, functools
from scipy.signal import butter, sosfiltfilt
P = dict(KKN=("NK", "KKN", "BHZ"), EVN=("IO", "EVN", "HHZ"))
@functools.lru_cache(8)
def day(s, d):
    n, k, c = P[s]; t0, sr, x = load(f"{CACHE}/{n}.{k}/{n}.{k}.--.{c}.{d}T000000.86400.mseed"); b = np.isnan(x); x = x - np.nanmedian(x); x[b] = 0; return t0 - T(d), sr, x
def wave(s, d, t, a, b, lo=2, hi=8, out=25):
    o, sr, x = day(s, d); i = int((t + a - 20 - o) * sr); n = int((b - a + 40) * sr)
    if i < 0 or i + n > len(x): return None
    y = sosfiltfilt(butter(4, [lo, hi], "band", fs=sr, output="sos"), x[i:i + n]); q = int(20 * sr); return y[q:len(y) - q][:: int(sr // out)]
def cc(u, v, sh=2, sr=25):
    """largest |normalised correlation| of the middle of v against u with shifts +-sh s; u is longer than v by sh s each side"""
    n = len(v); v = v - v.mean(); best = 0
    for k in range(len(u) - n + 1):
        w = u[k:k + n]; w = w - w.mean(); r = abs((w * v).sum()) / np.sqrt((w * w).sum() * (v * v).sum() + 1e-30); best = max(best, r)
    return best
def pair(s, A, B):
    ta = A[1] + (A[2] if s == "EVN" else 0); tb = B[1] + (B[2] if s == "EVN" else 0); u, v = wave(s, A[0], ta, -4, 8), wave(s, B[0], tb, -2, 6)
    return np.nan if u is None or v is None else cc(u, v)
def spec(s, d, t):
    """centroid frequency 1-20 Hz of the 12-s S window with the preceding noise power removed"""
    o, sr, x = day(s, d); f = lambda a: np.abs(np.fft.rfft((x[int((a - o) * sr):][: int(12 * sr)]) * np.hanning(int(12 * sr)))) ** 2
    F = np.fft.rfftfreq(int(12 * sr), 1 / sr); S_ = np.maximum(f(t - 3) - f(t - 45), 0); m = (F >= 1) & (F <= 20); return (F[m] * S_[m]).sum() / S_[m].sum()
if __name__ == "__main__":
    R = pickle.load(open(CACHE + "/e1.pkl", "rb")); ev = [(r[0], e[0], e[2], e[1]) for r in R for e in r[2] if e[1] >= 3]
    nine = [e for e in ev if e[0] == "20260826" and e[1] < 10270]; after = [e for e in ev if e[0] > "20260826" or (e[0] == "20260826" and e[1] > 12000)]; other = [e for e in ev if e[0] < "20260826"]
    print(len(nine), "events:", [str(T(e[0]) + e[1])[11:19] for e in nine], "after", len(after), "before", len(other))
    rows = []
    for i in range(len(nine)):
        for j in range(i + 1, len(nine)): rows.append((str(T(nine[i][0]) + nine[i][1])[11:19], str(T(nine[j][0]) + nine[j][1])[11:19], pair("KKN", nine[i], nine[j]), pair("EVN", nine[i], nine[j])))
    D = pd.DataFrame(rows, columns="event_a event_b cc_KKN cc_EVN".split()); D.round(3).to_csv("nine_events_pairs.csv", index=False); print(D.round(2).to_string())
    rng = np.random.default_rng(2); C = []
    pool = other + after; idx = sorted(rng.choice(len(pool), 60, replace=False), key=lambda i: pool[i][0])
    for i in idx:
        for n in rng.choice(9, 4, replace=False): C.append((pair("KKN", nine[n], pool[i]), pair("EVN", nine[n], pool[i])))
    C = np.array(C); C = C[np.isfinite(C).all(1)]
    print("nine v nine median", D[["cc_KKN", "cc_EVN"]].median().round(2).to_dict(), "both>=0.6:", int(((D.cc_KKN >= .6) & (D.cc_EVN >= .6)).sum()), "| nine v 60 others: median", np.median(C, 0).round(2), "p95", np.percentile(C, 95, 0).round(2), "max", C.max(0).round(2), "both>=0.6:", int(((C >= .6).all(1)).sum()), "of", len(C))
    sp = lambda e: (spec("KKN", e[0], e[1]), spec("EVN", e[0], e[1] + e[2]))
    A = np.array([sp(e) for e in nine]); B = np.array([sp(pool[i]) for i in idx]); print("centroid Hz nine: KKN", A[:, 0].round(1), "EVN", A[:, 1].round(1)); print("centroid Hz others: KKN median", np.nanmedian(B[:, 0]).round(1), np.nanpercentile(B[:, 0], [10, 90]).round(1), "EVN", np.nanmedian(B[:, 1]).round(1), np.nanpercentile(B[:, 1], [10, 90]).round(1))
    q = [e for e in after]; print("strong events after collapse (day, time, strength):", [(e[0][4:], str(T(e[0]) + e[1])[11:16], round(e[3], 1)) for e in sorted(q, key=lambda e: -e[3])[:12]])
