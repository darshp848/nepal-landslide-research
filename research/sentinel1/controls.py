"""Matched control slopes: the source mask itself, shifted to every place in the scene where the terrain matches.
Match on visible cells: mean slope +-8 deg, circular-mean aspect +-45 deg, mean elevation +-500 m, ice share +-0.3, visible share >= 0.4,
centre 1.5 km or more from the source. Same spirit as the `radar` track, but with the true outline instead of a disc."""
import functools

import numpy as np
from scipy.signal import fftconvolve

import rule


def _corr(a, m):
    return fftconvolve(a, m[::-1, ::-1], mode="same")


@functools.lru_cache(None)
def table(track, step=3):
    T = rule.terrain()
    s = T["src"] >= .5
    r, c = np.where(s)
    r0, c0 = int(round(r.mean())), int(round(c.mean()))
    h = 14
    m = s[r0 - h:r0 + h + 1, c0 - h:c0 + h + 1].astype("f8")
    v = (T[f"vis{track}"] >= .5).astype("f8")
    a = np.radians(T["asp"])
    n = np.maximum(_corr(v, m), 1e-6)
    q = {k: _corr(np.nan_to_num(x) * v, m) / n for k, x in dict(slope=T["slope"], h=T["h"], ice=(T["rgi"] >= .5) * 1.0, s=np.sin(a), c=np.cos(a)).items()}
    asp = np.degrees(np.arctan2(q["s"], q["c"])) % 360
    vis = n / m.sum()
    g = {k: q[k][r0, c0] for k in ("slope", "h", "ice")}
    g["asp"], g["vis"] = asp[r0, c0], vis[r0, c0]
    ok = (abs(q["slope"] - g["slope"]) <= 8) & (abs(q["h"] - g["h"]) <= 500) & (abs(q["ice"] - g["ice"]) <= .3) & (vis >= .4) & \
         (abs((asp - g["asp"] + 180) % 360 - 180) <= 45) & (T["dist"] >= 1500)
    ok[:h + 1], ok[-h - 1:], ok[:, :h + 1], ok[:, -h - 1:] = False, False, False, False
    k = np.zeros_like(ok)
    k[::step, ::step] = True
    rr, cc = np.where(ok & k)
    u = np.zeros(ok.shape, bool)
    for i, j in zip(rr, cc):
        u[i - h:i + h + 1, j - h:j + h + 1] |= m > 0
    return dict(m=m > 0, h=h, r0=r0, c0=c0, rr=rr, cc=cc, src=g, n=len(rr), independent=float(u.sum() / m.sum()))


def patch(a, t, i, j):
    h = t["h"]
    return a[i - h:i + h + 1, j - h:j + h + 1][t["m"]]


def stat(a, track, f=np.nanmean, part=None, min_cells=15):
    """f over visible cells of the source and each control. part: None, 'rock' or 'ice'. Returns (source, controls)."""
    T, t = rule.terrain(), table(track)
    ok = T[f"vis{track}"] >= .5
    if part:
        ok = ok & ((T["rgi"] >= .5) == (part == "ice"))
    b = np.where(ok, a, np.nan)

    def g(i, j):
        p = patch(b, t, i, j)
        p = p[np.isfinite(p)]
        return f(p) if len(p) >= min_cells else np.nan

    return g(t["r0"], t["c0"]), np.array([g(i, j) for i, j in zip(t["rr"], t["cc"])])
