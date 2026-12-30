"""Per-day features. Usage: s4_features.py NET.STA [--event-day]; 26 Aug 2026 is skipped unless --event-day is given.
1-Hz causal features for the detector: trailing 30-s RMS in LP1 0.02-0.05 Hz and LP2 0.03-0.08 Hz, trailing 10-s RMS in SP 1-5 Hz.
10-s RMS in precursor bands 0.1-1, 1-5, 5-10, 10-20 Hz, and an STA/LTA event list (2-10 Hz, 1 s / 30 s, on 4, off 1.5)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import glob, multiprocessing as mp
from scipy.signal import butter, sosfilt
from obspy.signal.trigger import recursive_sta_lta, trigger_onset
SENS = {"NK.KKN": 6.36672e8}
def sens(key):
    if key in SENS: return SENS[key]
    n, s = key.split("."); I = inv(n, s, "RS" if n == "AM" else "IRIS")
    for ch in I[0][-1].channels[::-1]:
        if ch.code in ("HHZ", "EHZ", "HNZ", "BHZ") and ch.response: return ch.response.instrument_sensitivity.value
def load(fn, sr=None):
    """float array on a regular grid + good-sample mask"""
    st = read(fn); sr = st[0].stats.sampling_rate
    st = Stream([t for t in st if t.stats.sampling_rate == sr])
    for t in st: t.data = t.data.astype("f8")
    t0 = min(t.stats.starttime for t in st); t1 = max(t.stats.endtime for t in st)
    n = int(round((t1 - t0) * sr)) + 1; x = np.full(n, np.nan)
    for t in st:
        i = int(round((t.stats.starttime - t0) * sr)); d = t.data[: n - i]; x[i:i + len(d)] = d
    return t0, sr, x
def filt(x, sr, a, b, n=2):
    return sosfilt(butter(n, [a, b], "band", fs=sr, output="sos"), x)
def features(x, sr, S):
    bad = np.isnan(x); x = x.copy(); m = np.nanmedian(x); x -= m
    # hold gaps at zero after removing the mean; mark 300 s after each gap as unusable for LP, 5 s for SP
    x[bad] = 0; x /= S
    k = int(sr); n = len(x) // k
    def sq(y): return (y[: n * k].reshape(n, k) ** 2).mean(1)
    def trail(v, w): c = np.cumsum(np.r_[0, v]); i = np.arange(1, n + 1); j = np.maximum(i - w, 0); return np.sqrt((c[i] - c[j]) / (i - j))
    f = {}
    f["lp1"] = trail(sq(filt(x, sr, .02, .05)), 30); f["lp2"] = trail(sq(filt(x, sr, .03, .08)), 30)
    s = sq(filt(x, sr, 1, 5)); f["sp"] = trail(s, 10)
    b = bad[: n * k].reshape(n, k).any(1)
    after = np.convolve(b.astype(float), np.ones(300), "full")[:n] > 0
    f["bad"] = after; f["gap"] = b
    m10 = n // 10
    for nm, a, c in (("b01", .1, 1), ("b1", 1, 5), ("b5", 5, 10), ("b10", 10, 20)):
        if c < sr / 2: f[nm] = np.sqrt(sq(filt(x, sr, a, c))[: m10 * 10].reshape(m10, 10).mean(1)).astype("f4")
    f["g10"] = b[: m10 * 10].reshape(m10, 10).any(1)
    y = filt(x, sr, 2, 10); r = recursive_sta_lta(y, int(sr), int(30 * sr)); r[: int(60 * sr)] = 0
    on = trigger_onset(r, 4, 1.5); ev = []
    for i, j in on:
        if not after[min(i // k, n - 1)]: ev.append((i / sr, (j - i) / sr, np.abs(y[i:j + 1]).max()))
    f["ev"] = np.array(ev).reshape(-1, 3)
    return f
def one(fn):
    key = ".".join(os.path.basename(fn).split(".")[:2]); out = fn.replace("/seis/", "/feat/").replace(".mseed", ".npz")
    if os.path.exists(out) or os.path.getsize(fn) == 0: return
    try:
        t0, sr, x = load(fn); f = features(x, sr, sens(key))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        np.savez_compressed(out, t0=t0.timestamp, sr=sr, cov=1 - np.isnan(x).mean(), **{k: v.astype("f4") if k in ("lp1", "lp2", "sp") else v for k, v in f.items()})
    except Exception as e: print("ERR", fn, type(e).__name__, e, flush=True)
if __name__ == "__main__":
    fs = []
    for k in sys.argv[1:]:
        if not k.startswith("--"): fs += [f for f in sorted(glob.glob(f"{CACHE}/{k}/*.mseed")) if int(f.split(".")[-2]) >= 2700]
    ev = "--event-day" in sys.argv
    fs = [f for f in fs if ("20260826T" in f) == ev]
    # the 27-min quake windows that touch 26 Aug 2026 were never requested as such; daily file of that date is the only one
    with mp.Pool(2) as p:
        for i, _ in enumerate(p.imap(one, fs)):
            if i % 100 == 0: print(i, len(fs), flush=True)
    print("DONE", len(fs))
