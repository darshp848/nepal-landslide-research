"""Causal single-station landslide detector on 1-Hz features (see s4_features.py)."""
import numpy as np, pandas as pd
def background(v, bad, lag=60, win=1800, minp=400):
    s = pd.Series(np.where(bad, np.nan, v)); return s.shift(lag).rolling(win, min_periods=minp).median().values
def detect(lp, sp, bad, bl, bs, A, B, R, W, dead=1800, quiet=300, details=False):
    """alarm index list. Onset: sp/background first reaches B. Alarm: within W s of an onset, lp/background >= A and
    log10(max lp since onset / max sp since onset) >= R. An onset counts only if it is a first arrival: in the
    `quiet` seconds before it sp stayed below B and lp below A/2 times background. bad samples never alarm."""
    with np.errstate(invalid="ignore", divide="ignore"):
        up = (sp >= B * bs) & ~bad; on = np.flatnonzero(up & ~np.r_[False, up[:-1]])
        hot = (lp >= A * bl) & ~bad
        busy = np.cumsum(np.r_[0, (up | (lp >= A / 2 * bl))])
    out = []; last = -10**9
    for i in on:
        if i - last < dead or i < quiet or busy[i] - busy[i - quiet] > 0: continue
        j = min(i + W + 1, len(lp)); h = np.flatnonzero(hot[i:j])
        if not len(h): continue
        r = np.log10(np.maximum.accumulate(lp[i:j]) / np.maximum.accumulate(sp[i:j]))
        k = h[r[h] >= R]
        if len(k): last = i + k[0]; out.append((last, i, r[k[0]], lp[last] / bl[last]) if details else last)
    return out
