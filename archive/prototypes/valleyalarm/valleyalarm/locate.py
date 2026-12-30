"""Rough position from a few stations, by trying every point of a grid.

Each station can give two observations: the start and strength of the long-period push ("lp"), and the start and
strength of the short-period shaking ("hf"). For every grid point the best origin time, force and short-period
magnitude are worked out, and the misfit is turned into a probability. This is ordinary grid-search location
with amplitudes added; the parts are old (see README, credits).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geo import dist_km
from .magnitude import ml_from_pgv


@dataclass(frozen=True)
class Obs:
    sta: str
    lat: float
    lon: float
    kind: str        # "lp" or "hf"
    t: float         # start of the signal, epoch seconds; nan if the level is known but the start is not
    log_a: float     # log10 of the strongest envelope so far, m/s


@dataclass
class Position:
    lat: float
    lon: float
    t0: float
    r90_km: float
    p_region: float
    log_force: float         # log10 newtons
    ml_hf: float             # nan if no short-period signal
    d_index: float           # short-period magnitude minus long-period magnitude
    log_like: float
    inliers: tuple           # stations whose times fit
    n_lp_in: int
    n_hf_in: int             # includes signals without a usable start
    worst_sigma: float
    p: np.ndarray            # probability on the grid


class Grid:
    """Fine grid inside the watched region, coarse ring outside, so a far source can be recognised as far."""

    def __init__(self, centre, region_km, step=0.1, far_deg=12.0, far_step=0.6):
        self.centre, self.region_km = tuple(centre), region_km
        w = region_km / 111.19 + 0.3
        k = 1 / np.cos(np.radians(centre[0]))
        a, b = np.meshgrid(np.arange(-w, w + step, step), np.arange(-w * k, w * k + step * k, step * k), indexing="ij")
        c, d = np.meshgrid(np.arange(-far_deg, far_deg + .01, far_step), np.arange(-far_deg * k, far_deg * k + .01, far_step * k), indexing="ij")
        fine = np.c_[a.ravel(), b.ravel()]
        far = np.c_[c.ravel(), d.ravel()]
        far = far[(np.abs(far[:, 0]) > w) | (np.abs(far[:, 1]) > w * k)]
        self.lat = np.r_[fine[:, 0], far[:, 0]] + centre[0]
        self.lon = np.r_[fine[:, 1], far[:, 1]] + centre[1]
        self.log_w = np.r_[np.zeros(len(fine)), np.full(len(far), 2 * np.log(far_step / step))]
        self.inside = dist_km(self.lat, self.lon, *centre) <= region_km
        self._d = {}

    def dist(self, lat, lon):
        key = (lat, lon)
        if key not in self._d:
            self._d[key] = np.maximum(dist_km(self.lat, self.lon, lat, lon), 5.0)
        return self._d[key]


def _wmedian(x, w):
    """Weighted median down the columns (axis 0)."""
    i = np.argsort(x, axis=0)
    xs, cw = np.take_along_axis(x, i, 0), np.cumsum(np.take_along_axis(w, i, 0), 0)
    k = np.argmax(cw >= 0.5 * cw[-1], axis=0)
    return xs[k, np.arange(x.shape[1])]


def log_lp_gain(d, L):
    return L.lp_g0 + L.lp_g1 * np.log10(d) + L.lp_g2 * d


P_SLOWNESS = 0.06       # s/km, typical P wave from 30-90 degrees away
_AZ = np.radians(np.arange(0, 360, 45))
_FRONTS = P_SLOWNESS * np.vstack([[0, 0], np.c_[np.sin(_AZ), np.cos(_AZ)]])


def _distant_p(obs, t, a, lp, L):
    """Log likelihood of nine flat wave fronts from below, equally strong at every station."""
    la, lo = np.array([o.lat for o in obs]), np.array([o.lon for o in obs])
    xy = np.c_[(lo - lo.mean()) * np.cos(np.radians(la.mean())), la - la.mean()] * 111.19
    timed = np.isfinite(t)
    st = np.where(lp, L.lp_t_sigma, L.hf_t_sigma)[:, None] * np.ones(len(_FRONTS))
    guess = np.where(timed, t, 0.0)[:, None] - xy @ _FRONTS.T
    r = np.abs(guess - _wmedian(guess, np.where(timed[:, None], 1 / st, 0.0))) / st
    like = -np.where(timed[:, None], np.minimum(r, L.cap) + np.log(st / L.hf_t_sigma), 0.0).sum(0)
    for k, s in ((lp, L.lp_a_sigma), (~lp, L.hf_a_sigma)):
        if k.any():
            like -= np.minimum(np.abs(a[k] - np.median(a[k])) / s, L.cap).sum()
    return like


def locate(obs, grid: Grid, rule, silent=(), now=None) -> Position | None:
    """obs: list of Obs. silent: (sta, lat, lon, noise) of healthy stations that saw no long-period signal."""
    if not obs:
        return None
    L = rule.laws
    d = np.stack([grid.dist(o.lat, o.lon) for o in obs])
    lp = np.array([o.kind == "lp" for o in obs])
    t = np.array([o.t for o in obs])[:, None]
    timed = np.isfinite(t)
    if not timed.any():
        return None
    base = np.nanmin(t)
    v, dl = np.where(lp, L.lp_v, L.hf_v)[:, None], np.where(lp, L.lp_delay, L.hf_delay)[:, None]
    st = np.where(lp[:, None], np.hypot(L.lp_t_sigma, 0.08 * d / L.lp_v), np.hypot(L.hf_t_sigma, L.hf_t_sigma_rel * d / L.hf_v))
    guess = np.where(timed, t - base, 0.0) - dl - d / v
    t0 = _wmedian(guess, np.where(timed, 1 / st, 0.0))
    rt = np.where(timed, np.abs(guess - t0) / st, 0.0)
    # a wider error must cost something, or far points would "fit" everything
    like = -(np.minimum(rt, L.cap) + np.where(timed, np.log(st / L.hf_t_sigma), 0.0)).sum(0)
    logf = np.full(d.shape[1], np.nan)
    ml = np.full(d.shape[1], np.nan)
    a = np.array([o.log_a for o in obs])[:, None]
    if lp.any():
        f = a[lp] - log_lp_gain(d[lp], L)
        logf = _wmedian(f, np.ones_like(f))
        like -= np.minimum(np.abs(f - logf) / L.lp_a_sigma, L.cap).sum(0)
    if (~lp).any():
        m = ml_from_pgv(10 ** a[~lp] * L.hf_peak_factor, d[~lp])
        ml = _wmedian(m, np.ones_like(m))
        like -= np.minimum(np.abs(m - ml) / L.hf_a_sigma, L.cap).sum(0)
    if lp.any() and now is not None:
        for _, la, lo, noise in silent:
            ds = grid.dist(la, lo)
            ratio = 10 ** (logf + log_lp_gain(ds, L)) / noise
            due = (now - base) > t0 + ds / L.lp_v + 40
            like -= np.where(due & (ratio > 2 * rule.pick.lp_on), 3.0, 0.0)
    top = (like + grid.log_w).max()
    p = np.exp(like + grid.log_w - top)
    # before looking, a distant P wave is taken to be as likely as a source anywhere in the watched region
    far = np.exp(_distant_p(obs, t[:, 0] - base, a[:, 0], lp, L) - top).mean() * grid.inside.sum() * L.distant_prior
    in_grid = float(p.sum() / (p.sum() + far))
    p /= p.sum()
    k = int(np.argmax(like))
    r = dist_km(grid.lat, grid.lon, grid.lat[k], grid.lon[k])
    order = np.argsort(r)
    r90 = float(r[order][np.searchsorted(np.cumsum(p[order]), 0.9)])
    good = rt[:, k] <= rule.decide.max_misfit_sigma
    names = {}
    for o, g in zip(obs, good):
        names[o.sta] = names.get(o.sta, True) and bool(g)
    mlp = logf[k] / 1.5 + L.mlp_offset
    return Position(float(grid.lat[k]), float(grid.lon[k]), float(base + t0[k]), max(r90, 5.0),
                    float(p[grid.inside].sum()) * in_grid, float(logf[k]), float(ml[k]), float(ml[k] - mlp), float(like[k]),
                    tuple(s for s, g in names.items() if g), int((good & lp).sum()), int((good & ~lp).sum()),
                    float(rt[:, k].max()), p)
