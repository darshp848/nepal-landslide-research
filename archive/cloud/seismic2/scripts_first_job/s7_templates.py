"""Registered template test: STA/LTA events of the last 6 h (20 largest) matched (|CC|>=0.7, 2-8 Hz, 6 s) over the previous 7 days.
Controls: every 4th eligible day (computing time). Writes precursor_templates.csv."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s5_run_detector import FEAT
import multiprocessing as mp, csv
from scipy.signal import butter, sosfiltfilt
from scipy.fft import rfft, irfft, next_fast_len
from s4_features import load
SR = 25
def day(d):
    p = f"{CACHE}/NK.KKN/NK.KKN.--.BHZ.{d.strftime('%Y%m%d')}T000000.86400.mseed"
    if not os.path.exists(p) or os.path.getsize(p) == 0: return None
    t0, sr, x = load(p); bad = np.isnan(x); x -= np.nanmean(x); x[bad] = 0
    y = sosfiltfilt(butter(4, [2, 8], "band", fs=sr, output="sos"), x)[::2]
    out = np.zeros(86400 * SR + SR); i = int(round((t0 - d) * SR)); i0 = max(i, 0); m = min(len(out) - i0, len(y) - (i0 - i)); out[i0:i0 + m] = y[i0 - i:i0 - i + m]
    return out.astype("f4")
def cc(x, tm):
    n = len(tm); N = next_fast_len(len(x) + n); tm = tm - tm.mean(); tm = tm / np.sqrt((tm ** 2).sum())
    return N, tm
def one(ds):
    t = T(ds) + 10330 - 60; d0 = T(ds); X = [day(d0 - 86400 * k) for k in range(7, -1, -1)]
    if any(x is None for x in X): return ds, None
    x = np.concatenate([v[: 86400 * SR] for v in X]); base = d0 - 7 * 86400; e = int((t - base) * SR)
    ev = np.concatenate([np.load(f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.{(d0 - 86400 * k).strftime('%Y%m%d')}T000000.86400.npz")["ev"] * [1, 1, 1] + [float(np.load(f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.{(d0 - 86400 * k).strftime('%Y%m%d')}T000000.86400.npz")["t0"]), 0, 0] for k in (1, 0)])
    ev = ev[(ev[:, 0] >= t.timestamp - 21600) & (ev[:, 0] < t.timestamp - 6)]
    if not len(ev): return ds, dict(n_templates=0, last=0., before=0., stat=1.)
    ev = ev[np.argsort(-ev[:, 2])[:20]]; s = max(e - 7 * 86400 * SR, 0); x = x[s:e]; n = 6 * SR
    c = np.cumsum(np.r_[0., x.astype("f8") ** 2]); en = np.sqrt(np.maximum(c[n:] - c[:-n], 1e-30))
    B = 2 ** 18; step = B - n + 1; Fx = [rfft(x[i:i + B].astype("f4"), B) for i in range(0, len(x) - n + 1, step)]
    hits = set(); own = (ev[:, 0] - base.timestamp) * SR - s
    for o in own:
        o = int(o) - SR // 2; o = max(min(o, len(x) - n), 0); tm = x[o:o + n].astype("f8"); tm = (tm / max(np.sqrt((tm ** 2).sum()), 1e-30)).astype("f4"); Ft = np.conj(rfft(tm, B))
        r = np.concatenate([irfft(f * Ft, B)[:step] for f in Fx])[: len(en)] / en
        k = np.flatnonzero(np.abs(r) >= .7); k = k[np.abs(k - o) > 2 * SR]
        hits |= set((k // (4 * SR)).tolist())
    h = np.array(sorted(hits)); h = h[np.r_[True, np.diff(h) > 1]] if len(h) else h
    h = h * 4 / 3600; T1 = len(x) / SR / 3600; l = (h >= T1 - 24).sum() / 24; b = (h < T1 - 24).sum() / (T1 - 24)
    return ds, dict(n_templates=len(ev), last=l, before=b, stat=(l + .05) / (b + .05))
if __name__ == "__main__":
    import pandas as pd
    C = pd.read_csv(CACHE + "/hours_controls.csv"); D = [d for d in C.day if d != "2026-08-26"][::4]; rows = []
    with mp.Pool(2) as p:
        for i, (d, r) in enumerate(p.imap(one, ["2026-08-26"] + D)):
            if r: rows.append(dict(day=d, **r))
            if i % 10 == 0: print(i, len(D), d, r, flush=True)
    R = pd.DataFrame(rows); R.to_csv("precursor_templates.csv", index=False); x = R[R.day == "2026-08-26"].stat.iloc[0]; c = R[R.day != "2026-08-26"].stat
    print("DONE target", R.iloc[0].to_dict(), "controls", len(c), "median", c.median(), "p95", c.quantile(.95), "p", (1 + (c >= x).sum()) / (1 + len(c)))
