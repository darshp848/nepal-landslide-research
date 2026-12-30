"""R05 second measure: two-band range change of the most coherent 11 % of a watched outline (procedure M2 of R03), against the same 500-1500 m ring. No network."""
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.affinity import rotate

import watch

NC = int(round(0.083e6 / 800))  # cells of 40 x 20 m
E8 = np.ones((3, 3))
HR, HC = 104, 52  # half sizes in 20 m rows and 40 m columns
_t = {}


def template(aspect):
    k = int(round(aspect / 10.0)) % 36
    if k not in _t:
        p = rotate(watch.SCAR, -(k * 10.0 - watch.SCAR_ASPECT), origin=(0, 0))
        m = ~geometry_mask([p], (2 * HR + 1, 2 * HC + 1), from_origin(-(HC + 0.5) * 40, (HR + 0.5) * 20, 40, 20))
        d = ndi.distance_transform_edt(~m, sampling=(20, 40))
        _t[k] = (m, (d >= watch.PAR["r0"]) & (d <= watch.PAR["r1"]))
    return _t[k]


def prepare(b1, b2, xb, yb, fA, fB, wr, c20, x20, y20, T, x80, y80):
    """b1, b2: band-B images (40 m x 5 m); wr: wrapped band-A phase, complex, on 20 m; c20 its coherence. Returns everything on 40 m x 20 m."""
    wr = np.nan_to_num(wr)
    w = ndi.uniform_filter(wr.real, 3) + 1j * ndi.uniform_filter(wr.imag, 3)
    ci, ri = np.clip(np.round((xb - x20[0]) / 20).astype(int), 0, len(x20) - 1), np.clip(np.round((y20[0] - yb) / 20).astype(int), 0, len(y20) - 1)
    pa = w[np.ix_(ri, ci)]
    b1, b2 = np.nan_to_num(b1), np.nan_to_num(b2)
    r4 = lambda a: a[:a.shape[0] // 4 * 4].reshape(-1, 4, a.shape[1]).sum(1)  # noqa: E731
    D = r4(b1 * np.conj(b2) * np.conj(pa / (np.abs(pa) + 1e-12)))
    P1, P2 = r4(np.abs(b1) ** 2), r4(np.abs(b2) ** 2)
    x, y = xb, yb[:len(yb) // 4 * 4].reshape(-1, 4).mean(1)
    i8, j8 = np.clip(np.round((y80[0] - y) / 80).astype(int), 0, len(y80) - 1), np.clip(np.round((x - x80[0]) / 80).astype(int), 0, len(x80) - 1)
    at = lambda k: T[k][np.ix_(i8, j8)]  # noqa: E731
    ok = (at("lay") + at("sha") < watch.PAR["vis"]) & ~at("rgi").astype(bool) & (P1 > 0) & (P2 > 0) & (np.abs(D) > 0)
    c = np.nan_to_num(c20)
    c = 0.5 * (c + np.roll(c, -1, 1))
    c = c[np.ix_(np.clip(np.round((y20[0] - y) / 20).astype(int), 0, c.shape[0] - 1), np.clip(np.round((x - 10 - x20[0]) / 20).astype(int), 0, c.shape[1] - 1))]
    return dict(D=D, P1=P1, P2=P2, ok=ok, c=c, x=x, y=y, K=watch.C0 / (4 * np.pi * (fB - fA)) * 100)


def pick(c, ok):
    """Connected piece of NC cells with the highest coherence (cut found by bisection), as in R03."""
    if ok.sum() < NC:
        return None
    lo, hi, best = 0.0, 1.0, None
    for _ in range(14):
        t = 0.5 * (lo + hi)
        m = ok & (c > t)
        lab, n = ndi.label(ndi.binary_dilation(m, E8), E8)
        s = ndi.sum(m, lab, range(1, n + 1)) if n else [0]
        if max(s) >= NC:
            lo, best = t, m & (lab == int(np.argmax(s)) + 1)
        else:
            hi = t
    return best


def read_twoband(q, cx, cy, aspect):
    """Two-band range change (cm) of the outline centred at map position cx, cy; None with a reason if it cannot be measured."""
    m, g = template(aspect)
    r, c = int(round((q["y"][0] - cy) / 20)), int(round((cx - q["x"][0]) / 40))
    if r < HR or c < HC or r + HR >= len(q["y"]) or c + HC >= len(q["x"]):
        return dict(v=None, why="edge")
    s = (slice(r - HR, r + HR + 1), slice(c - HC, c + HC + 1))
    ok = q["ok"][s]
    if (ok & g).sum() < watch.PAR["ring_min"] * g.sum():
        return dict(v=None, why="ring")
    p = pick(q["c"][s], ok & m)
    if p is None:
        return dict(v=None, why="cells")
    D, P1, P2 = q["D"][s], q["P1"][s], q["P2"][s]
    z = D[p].sum()
    k = float(abs(z) / np.sqrt(P1[p].sum() * P2[p].sum() + 1e-20))
    u = (D / np.sqrt(P1 * P2 + 1e-20))[ok & g].mean()
    if k < watch.PAR["coh2"] or abs(u) < 0.10:
        return dict(v=None, coh=k, ring_coh=float(abs(u)), why="coherence")
    return dict(v=float(np.angle(z * np.conj(u)) * q["K"]), coh=k, ring_coh=float(abs(u)), why="")
