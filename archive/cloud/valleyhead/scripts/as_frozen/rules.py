"""valleyhead: the alarm rules. They see only the past of one or two stations (causal), one value per second.
A = log10 loudness 1-5 Hz (m/s), S = onset sharpness, N = log10 usual loudness (median over the 30 days before)."""
import numpy as np
REARM, GAP = 600, 120           # s: one alarm per episode
def ratio(A, N):
    """loudness, 5-s running mean of power, over the usual loudness; gaps count as silence but are masked"""
    p = np.where(np.isfinite(A), 10. ** (2 * np.nan_to_num(A)), 0.); c = np.concatenate([[0.], np.cumsum(p)])
    q = np.empty_like(p); i = np.arange(len(p)); j = np.maximum(i - 4, 0); q = (c[i + 1] - c[j]) / (i + 1 - j)
    return np.sqrt(np.maximum(q, 0)) / 10. ** N
def episodes(r, k, D):
    """times (s) when loudness has been >= k for 90 % of the last D seconds; one per episode"""
    on = r >= k; c = np.concatenate([[0], np.cumsum(on)]); n = len(r)
    if n <= D: return np.zeros(0, int)
    t = np.arange(D - 1, n); hit = t[(c[t + 1] - c[t + 1 - D]) >= .9 * D]
    if not len(hit): return hit
    out = [hit[0]]; last = hit[0]
    for h in hit[1:]:
        if h - last > GAP and h - out[-1] > REARM: out.append(h)
        last = h
    return np.array(out)
def feats(r, rc, S, t, k, D):
    """what the signal looks like at alarm second t, from the past only.
    sharp: strongest sudden jump (first and second earthquake waves); rise: s from first loud second to the loudest;
    med: usual loudness of the loud part; contrast: the same against the last half hour (stands out from the weather);
    hold: is it still loud in the last 10 s; ca: log10 of 5-15 Hz over 1-5 Hz (wind and water are high-pitched)"""
    a = max(t - D - 10, 0); w = r[a:t + 1]; on = np.flatnonzero(w >= k); s = S[a:t + 1]; s = s[np.isfinite(s)]
    pre = r[max(a - 1800, 0):max(a - 30, 1)]; pre = pre[pre > 0]; q = np.median(pre) if len(pre) > 300 else np.nan
    if not len(on): return dict(sharp=99., rise=0, med=0., peak=0., contrast=0., hold=0., ca=np.nan)
    i = on[0]; ca = np.median(rc[a + i:t + 1] - np.log10(np.maximum(r[a + i:t + 1], 1e-3))) if rc is not None else np.nan
    return dict(sharp=float(s.max()) if len(s) else 99., rise=int(np.argmax(w) - i), med=float(np.median(w[i:])), peak=float(w.max()),
                contrast=float(np.median(w[i:]) / q), hold=float(np.sqrt(np.mean(w[-10:] ** 2)) / w.max()), ca=float(ca))
def prepare(A, C, N):
    r = ratio(A, N); return r, (np.log10(np.maximum(ratio(C, N), 1e-3)) if np.isfinite(C).any() else None)
def rule_a(r, rc, S, p): return episodes(r, p['k'], p['D'])
def passes_b(f, p):
    return (f['sharp'] <= p['smax'] and f['contrast'] >= p['cmin'] and f['hold'] >= p['hmin'] and f['rise'] >= p['rmin']
            and f['med'] >= p['gmin'] and not f['ca'] < p['camin'] and not f['ca'] > p['camax'])
def rule_b(r, rc, S, p):
    return np.array([x for x in episodes(r, p['k'], p['D']) if passes_b(feats(r, rc, S, x, p['k'], p['D']), p)], int)
def rule_c(t1, t2, p):
    """both stations ring within w seconds; the alarm is the later one"""
    out = [max(x, t2[np.argmin(abs(t2 - x))]) for x in t1 if len(t2) and abs(t2 - x).min() <= p['w']]
    return np.array(sorted(set(out)), int)
def onset(r, t0, before=60, after=240):
    """first shaking of a known collapse: walk back from the loudest second near the listed time to the last quiet spell"""
    a, b = max(t0 - before, 0), min(t0 + after, len(r)); w = r[a:b]
    if b - a < 60 or not np.isfinite(w).any() or w.max() <= 0: return None
    q = r[max(t0 - 900, 0):max(t0 - 120, 1)]; q = q[q > 0]; n = np.median(q) if len(q) > 60 else 1.
    pk = a + int(np.argmax(w))
    if r[pk] < 3 * n: return None
    i = pk; low = 0
    while i > max(a - 60, 0) and low < 3:
        i -= 1; low = low + 1 if r[i] < 2 * n else 0
    return i + low, pk, float(r[pk] / n)
