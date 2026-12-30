"""riverside: the three alarm rules. They see only the past (causal). One value per second.
usual level = median loudness of the previous 24 h, renewed every 10 min, needs 12 healthy hours, else the station counts as NOT MEASURABLE."""
import numpy as np
D, SHARE, REARM = 120, .9, 1800     # rule (a) by the task: 2 minutes; one alarm per episode, re-armed after 30 min below the threshold
def usual(A, sig=None, step=600, back=86400, need=43200):
    """sig = one label per day (channel, sampling); after a change of instrument the level is learned afresh, so a change never rings"""
    if sig is not None and len({x for x in sig if x}) > 1:
        out, i = [], 0
        while i < len(sig):
            j = i + 1
            while j < len(sig) and (sig[j] == sig[i] or sig[j] is None): j += 1
            out.append(usual(A[i * 86400:j * 86400])); i = j
        return np.concatenate(out)
    n = len(A); N = np.full(n, np.nan, np.float32); sub = A[::5]
    for t in range(0, n, step):
        w = sub[max(t - back, 0) // 5:t // 5]; w = w[np.isfinite(w)]
        if len(w) * 5 >= need: N[t:t + step] = np.median(w)
    return N
def ratio(A, N): return A - N       # log10 (loudness / usual); NaN where not measurable
def hits(q, k):
    """seconds at which loudness has been >= k times usual for 90 % of the last 2 min (at least 100 of 120 s healthy)"""
    f = np.isfinite(q); on = np.where(f, q, -9) >= np.log10(k)
    cf, co = np.concatenate([[0], np.cumsum(f)]), np.concatenate([[0], np.cumsum(on)]); i = np.arange(D, len(q) + 1); h = np.zeros(len(q), bool)
    a, b = cf[i] - cf[i - D], co[i] - co[i - D]; h[D - 1:] = (a >= 100) & (b >= SHARE * a); return h
def episodes(h):
    t = np.flatnonzero(h)
    if not len(t): return []
    c = np.flatnonzero(np.diff(t) > REARM); s = np.concatenate([[t[0]], t[c + 1]]); e = np.concatenate([t[c], [t[-1]]]); return list(zip(s.tolist(), e.tolist()))
def rule_a(q, k): return [s for s, _ in episodes(hits(q, k))]
def rule_b(q, S, k, wait, hold, smax):
    """(a) and: the episode has lasted `wait` s, the last minute is still >= hold x the loudest 10 s so far (slow to fade),
    and no jump sharper than smax since 10 s before the rise (no earthquake-like first or second wave). Rings at the first second all hold."""
    h = hits(q, k); out = []; z = np.where(np.isfinite(q), q, 0.)
    for s, e in episodes(h):
        a = max(s - D, 0); e2 = min(e + 1, a + 7200, len(q)); w = z[a:e2]; c = np.concatenate([[0], np.cumsum(w)]); m = len(w); i = np.arange(m)
        l60 = np.full(m, -9.); l60[59:] = (c[60:] - c[:-60]) / 60 if m >= 60 else -9.
        l10 = np.full(m, -9.); l10[9:] = (c[10:] - c[:-10]) / 10 if m >= 10 else -9.
        pk = np.maximum.accumulate(l10); v = np.nan_to_num(S[max(a - 10, 0):e2], nan=0.); sh = np.maximum.accumulate(v)[-m:]
        g = np.flatnonzero((i >= wait) & h[a:e2] & (l60 >= pk + np.log10(hold)) & (sh <= smax))
        if len(g): out.append(a + int(g[0]))
    return out
def rule_c(up, lo, km):
    """the same rule rings on both stations, the lower one later, at a front speed between 1 and 30 m/s; the alarm is the lower station's"""
    a, b = km * 1000 / 30, km * 1000 / 1.; up = np.array(up, float); return [t for t in lo if len(up) and ((t - up >= a) & (t - up <= b)).any()]
