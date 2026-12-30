"""Shared code of the registered coherence test (see registered_coherence.md). No case-specific numbers in here.

Data: HyP3 INSAR_ISCE_BURST products (5x1 looks, 20 m UTM pixels). Layers used: corr, dem, lv_theta (elevation angle of the direction to the
satellite), lv_phi (its direction, from east, anticlockwise). Every pair of one case and track is put on one grid, +-20 km around the scar."""
import json
import pathlib

import numpy as np
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

R = pathlib.Path(".")
Q = R / "data/s1slc/coh"
PX = 20.0
HALF = 20000.0

# ---- registered numbers (Rule A) ----
MIN_PX = 100          # visible pixels in the scar (0.04 km2)
MIN_VIS = 0.40        # visible share of the scar
MIN_USUAL = 0.45      # usual coherence of the scar; below this there is no room for a drop
MIN_YEARS = 2         # other years needed for the usual value
MAX_YEARS = 4
MAX_SHIFT = 12        # days between mid-dates of a pair and its partner in another year
STEP = 5              # candidate places every 5 pixels (100 m)
FAR = 1500.0          # metres from the scar centre, plus the scar's own half-length
NMIN = 100
P_HIT = 0.01
MIN_DROP = 0.10       # a smaller drop is not a loss of coherence, whatever its rank (seen on Langtang in ordinary years)
LADDER = (dict(h=300, slope=8, asp=45, ice=.2, vis=.3, usual=.10), dict(h=500, slope=8, asp=90, ice=.2, vis=.3, usual=.15))


def visible(dem, theta, phi):
    """Layover and shadow for parallel rays with the mean look direction. True where neither happens and the slope is not badly foreshortened."""
    th, ph = float(np.nanmedian(theta)), float(np.nanmedian(phi))  # elevation angle, direction to the satellite (from east, anticlockwise)
    z = np.where(np.isfinite(dem), dem, np.nanmedian(dem)).astype("f8")
    deg = np.degrees(ph)  # rotate so that +column points away from the satellite
    # image coordinates: x = col, y = -row. Direction away from the satellite: angle ph + 180
    rot = deg + 180.0
    z0 = z.min()
    a = ndi.rotate(z - z0, -rot, reshape=True, order=1, cval=np.nan, prefilter=False)
    x = np.arange(a.shape[1])[None] * PX
    b = np.where(np.isfinite(a), a, -1e9)
    ct, st = np.cos(th), np.sin(th)
    # shadow: height above the ray plane, compared with everything nearer the satellite
    s = np.where(np.isfinite(a), a * ct + x * st, -1e9)
    shadow = s < np.maximum.accumulate(s, 1) - 1e-6
    # slant range grows away from the satellite; layover where it is not unique along the line
    r = np.where(np.isfinite(a), x * ct - a * st, np.nan)
    r1 = np.where(np.isfinite(r), r, -np.inf)
    r2 = np.where(np.isfinite(r), r, np.inf)
    lay = (r1 < np.maximum.accumulate(r1, 1) - 1e-6) | (r2 > np.minimum.accumulate(r2[:, ::-1], 1)[:, ::-1] + 1e-6)
    dr = np.gradient(np.where(np.isfinite(a), r, 0.0), PX, axis=1)
    dz = np.gradient(np.where(np.isfinite(a), a, 0.0), PX, axis=1)
    stretch = dr / np.sqrt(1 + dz**2)  # slant metres per metre of ground along the slope
    bad = shadow | lay | (stretch < 0.3) | (b < -1e8)
    back = ndi.rotate(bad.astype("f4"), rot, reshape=True, order=1, cval=1.0, prefilter=False)
    i, j = (back.shape[0] - z.shape[0]) // 2, (back.shape[1] - z.shape[1]) // 2
    return back[i:i + z.shape[0], j:j + z.shape[1]] < 0.5


def terrain(dem):
    h = ndi.gaussian_filter(dem.astype("f8"), 1.5)
    gy, gx = np.gradient(h, -PX, PX)
    return np.degrees(np.arctan(np.hypot(gx, gy))), np.arctan2(-gx, -gy)  # slope in degrees, aspect in radians from north


def footprint(mask):
    r, c = np.where(mask)
    r0, c0 = int(round(r.mean())), int(round(c.mean()))
    h = int(max(abs(r - r0).max(), abs(c - c0).max())) + 1
    m = np.zeros((2 * h + 1, 2 * h + 1), bool)
    m[r - r0 + h, c - c0 + h] = True
    return m, r0, c0


def total(a, m):
    """Sum of a over the footprint m placed at every pixel."""
    return fftconvolve(np.nan_to_num(a).astype("f8"), m[::-1, ::-1].astype("f8"), mode="same")


class Places:
    """The scar and every copy of its outline moved to another place on the grid."""

    def __init__(self, scar, dem, vis, ice):
        self.m, self.r0, self.c0 = footprint(scar)
        self.vis = vis
        v = vis.astype("f8")
        n = total(v, self.m)
        self.n = np.maximum(n, 1e-6)
        slope, asp = terrain(dem)
        self.size = self.m.sum()
        self.f = dict(vis=n / self.size, h=total(dem * v, self.m) / self.n, slope=total(slope * v, self.m) / self.n, ice=total(ice * v, self.m) / self.n,
                      asp=np.arctan2(total(np.sin(asp) * v, self.m), total(np.cos(asp) * v, self.m)))
        h = self.m.shape[0] // 2
        rr, cc = np.mgrid[h + 1:dem.shape[0] - h - 1:STEP, h + 1:dem.shape[1] - h - 1:STEP]
        d = np.hypot(rr - self.r0, cc - self.c0) * PX
        ok = d > FAR + h * PX
        self.rr, self.cc = rr[ok], cc[ok]

    def at(self, a):
        """value at the scar, values at the candidate places"""
        return a[self.r0, self.c0], a[self.rr, self.cc]

    def mean(self, coh):
        """Mean coherence over visible, valid pixels; NaN where fewer than 80 % of the visible pixels are valid."""
        ok = self.vis & np.isfinite(coh) & (coh > 0)
        k = total(ok, self.m)
        out = total(np.where(ok, coh, 0), self.m) / np.maximum(k, 1e-6)
        out[(k < .8 * self.n) | (k < .5)] = np.nan
        return out

    def matched(self, usual, lim):
        s = {k: v[self.r0, self.c0] for k, v in self.f.items()}
        c = {k: v[self.rr, self.cc] for k, v in self.f.items()}
        us, uc = self.at(usual)
        da = np.abs(np.degrees(np.angle(np.exp(1j * (c["asp"] - s["asp"])))))
        return (np.abs(c["h"] - s["h"]) <= lim["h"]) & (np.abs(c["slope"] - s["slope"]) <= lim["slope"]) & (da <= lim["asp"]) & (np.abs(c["ice"] - s["ice"]) <= lim["ice"]) & \
               (np.abs(c["vis"] - s["vis"]) <= lim["vis"]) & (np.abs(uc - us) <= lim["usual"])


def rule_a(pl, event, others, min_years=MIN_YEARS):
    """event: footprint-mean map of the pair in question; others: maps of the same weeks in other years.
    Returns the drop, its rank among matched places and whether it is a hit. min_years=1 only for the cases reported apart."""
    if len(others) < min_years:
        return dict(usable=False, why=f"only {len(others)} other years")
    usual = np.nanmedian(np.array(others), 0)
    us, _ = pl.at(usual)
    e, ec = pl.at(event)
    if not np.isfinite(us) or not np.isfinite(e):
        return dict(usable=False, why="no valid coherence at the scar")
    out = dict(usable=True, usual=round(float(us), 3), now=round(float(e), 3), drop=round(float(us - e), 3), years=len(others))
    if us < MIN_USUAL:
        return {**out, "usable": False, "why": f"usual coherence {us:.2f} below {MIN_USUAL}"}
    d = pl.at(usual)[1] - ec
    for k, lim in enumerate(LADDER):
        q = pl.matched(usual, lim) & np.isfinite(d)
        if q.sum() >= NMIN:
            break
    else:
        return {**out, "usable": False, "why": f"only {int(q.sum())} matched places"}
    ge = int((d[q] >= us - e).sum())
    p = (ge + 1) / (q.sum() + 1)
    u = np.zeros(event.shape, bool)
    u[pl.rr[q], pl.cc[q]] = True
    area = total(u, pl.m[::-1, ::-1]) > .5
    return {**out, "matched": int(q.sum()), "independent": int(area.sum() / pl.size), "ladder": k + 1, "as_large": ge, "p": round(float(p), 4), "hit": bool(p <= P_HIT and us - e >= MIN_DROP),
            "matched_median_drop": round(float(np.median(d[q])), 3)}


def load_case(case, track):
    d = Q / case / f"T{track:03d}"
    g = np.load(d / "geom.npz")
    return d, {k: g[k] for k in g.files}, json.load(open(d / "meta.json"))
