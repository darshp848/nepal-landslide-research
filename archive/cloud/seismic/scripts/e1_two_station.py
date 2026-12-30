"""Exploratory E1: two-station (KKN, EVN) differential-lag event counts, 1 Jul-14 Sep 2026."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s4_features import load
import multiprocessing as mp, pandas as pd
from scipy.signal import butter, sosfiltfilt, find_peaks
DT = .5; N = 172800
def env(net, sta, ch, d):
    p = f"{CACHE}/{net}.{sta}/{net}.{sta}.--.{ch}.{d}T000000.86400.mseed"; g = np.full(N, np.nan)
    if not os.path.exists(p) or not os.path.getsize(p): return g
    t0, sr, x = load(p); bad = np.isnan(x); x = x - np.nanmedian(x); x[bad] = 0
    y = sosfiltfilt(butter(4, [2, 8], "band", fs=sr, output="sos"), x); k = int(round(sr * DT)); m = len(y) // k
    e = np.sqrt((y[: m * k].reshape(m, k) ** 2).mean(1)); b = bad[: m * k].reshape(m, k).any(1); b = np.convolve(b, np.ones(9), "same") > 0; e[b] = np.nan
    i = int(round((t0 - T(d + "T00:00:00")) / DT)); j = max(i, 0); e = e[j - i:]; q = min(N - j, len(e)); g[j:j + q] = e[:q]; return g
def snr(e):
    s = pd.Series(e); return (s.rolling(6, center=True, min_periods=4).mean() / s.shift(8).rolling(1200, min_periods=400).median()).values
def events(K, E, lag, thr=2.0):
    """times (s) where both ratios reach thr with EVN later than KKN by lag+-4 s"""
    best = np.full(len(K), -np.inf); bl = np.zeros(len(K))
    for l in range(int((lag - 4) / DT), int((lag + 4) / DT) + 1):
        s = np.full(len(K), np.nan)
        if l >= 0: s[: len(K) - l] = np.fmin(K[: len(K) - l], np.where(np.isnan(E[l:]), -np.inf, E[l:]))
        else: s[-l:] = np.fmin(K[-l:], np.where(np.isnan(E[:l]), -np.inf, E[:l]))
        s = np.where(np.isfinite(s) & ~np.isnan(K), s, -np.inf); u = s > best; best[u] = s[u]; bl[u] = l * DT
    b = np.where(np.isfinite(best), best, 0); p, _ = find_peaks(b, height=thr, distance=int(20 / DT)); out = []
    up = np.nan_to_num(K) > 2
    for i in p:
        a = c = i
        while a > 0 and up[a - 1]: a -= 1
        while c < len(up) - 1 and up[c + 1]: c += 1
        if (c - a) * DT <= 60: out.append((i * DT, b[i], bl[i], K[i]))
    return np.array(out).reshape(-1, 4)
def one(d):
    K, E = snr(env("NK", "KKN", "BHZ", d)), snr(env("IO", "EVN", "HHZ", d)); ok = np.isfinite(K) & np.isfinite(E)
    return d, ok.reshape(-1, 7200).mean(1), events(K, E, 21.8), events(K, E, -21.8)
if __name__ == "__main__":
    import pickle; E2 = "e2" in sys.argv      # E2: new days, same event rule
    D = [(T("2026-07-01") + 86400 * i).strftime("%Y%m%d") for i in range(76)] if not E2 else [(T(a) + 86400 * i).strftime("%Y%m%d") for a, n in (("2024-07-01", 107), ("2026-09-15", 31)) for i in range(n)]
    with mp.Pool(2) as p: R = p.map(one, D, chunksize=2)
    pickle.dump(R, open(CACHE + ("/e2.pkl" if E2 else "/e1.pkl"), "wb")); print("DONE", len(R))
