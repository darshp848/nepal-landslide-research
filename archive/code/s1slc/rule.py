"""Blind rule for S1 (80 m cells). Phase part copied from code/nisar/rule.py (state of 23 Dec 2026 18:31) with C-band inputs;
coherence part added here. Everything within 5 km of the source is NaN unless blind=False."""
import datetime as dt
import functools
import json

import geopandas as gpd
import numpy as np
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from s1 import D, R

W, N, RES, PX = 325000, 3148000, 20.0, 80.0
KM2 = PX * PX / 1e6
SRC = (355364.0, 3130032.0)
LAM = 5.5465763
PAR = dict(Cmin=0.35, floor=0.4, k=8.0, amin=0.10, slope=25.0, glac=0.5, persist=0.3, k2=4.0)  # frozen, see notes/s1slc.md


def blk(a, f=np.mean, k=4):
    return f(a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).astype("f4"), axis=(1, 3))


@functools.lru_cache(None)
def terrain():
    fn = D / "terrain80.npz"
    if fn.exists():
        z = np.load(fn)
        return {k: z[k] for k in z.files}
    g = np.load(D / "geom.npz")
    h = blk(g["z"])
    gy, gx = np.gradient(ndi.gaussian_filter(h, 0.7), -PX, PX)
    T = dict(h=h, slope=np.degrees(np.arctan(np.hypot(gx, gy))), asp=np.degrees(np.arctan2(-gx, -gy)) % 360, src=blk(g["src"]))
    for t in (19, 121, 85):
        los = g[f"los{t}"]
        u = -los[:2] / np.hypot(*los[:2])
        g20y, g20x = np.gradient(g["z"], -RES, RES)
        st = g[f"str{t}"] * np.cos(np.arctan(g20x * u[0] + g20y * u[1]))  # slant metres per metre along the slope
        T[f"vis{t}"] = blk(~g[f"lay{t}"] & ~g[f"sha{t}"] & (st >= 0.3))
        T[f"lay{t}"], T[f"sha{t}"], T[f"sen{t}"] = blk(g[f"lay{t}"]), blk(g[f"sha{t}"]), blk(g[f"sen{t}"])
    r = gpd.read_file(R / "data/nisar/rgi7_clip.geojson").to_crs(32645)
    ny, nx = g["z"].shape
    m = rasterize(list(r.geometry), (ny, nx), transform=Affine(RES, 0, W, 0, -RES, N))
    T["rgi"] = blk(m)
    y, x = N - PX * (np.arange(h.shape[0]) + 0.5), W + PX * (np.arange(h.shape[1]) + 0.5)
    X, Y = np.meshgrid(x, y)
    T["dist"] = np.hypot(X - SRC[0], Y - SRC[1])
    T["X"], T["Y"] = X, Y
    np.savez_compressed(fn, **{k: v.astype("f4") if k not in "XY" else v for k, v in T.items()})
    return T


def days(p):
    a, b = p.split("_")[1:]
    return (dt.datetime.strptime(b, "%Y%m%d") - dt.datetime.strptime(a, "%Y%m%d")).days


def seq(track, year, last="0826"):
    """Consecutive pairs of a summer, in time order."""
    ps = sorted(k for k in json.load(open(D / "jobs.json")) if k.startswith(f"T{track:03d}_{year}"))
    ds = sorted({d for p in ps for d in p.split("_")[1:]})
    out = [f"T{track:03d}_{a}_{b}" for a, b in zip(ds, ds[1:])]
    return [p for p in out if p in ps and p.split("_")[2][4:] < last]


def load(p, blind=True):
    z = np.load(D / "hyp" / f"{p}.npz")
    o = {k: z[k].astype("f8") for k in ("re", "im", "unw", "coh", "comp", "n", "nu")}
    if blind:
        q = terrain()["dist"] < 5000
        for k in ("unw", "coh", "re", "im"):
            o[k][q] = np.nan
    return o


def ring(r0=500.0, r1=1500.0):
    n = int(r1 // PX) + 1
    i, j = np.mgrid[-n:n + 1, -n:n + 1]
    d = np.hypot(i, j) * PX
    return (d >= r0) & (d <= r1)


def ring_median(v, frac=0.25, step=3, nmax=160):
    foot = ring()
    n = foot.shape[0] // 2
    ii, jj = np.where(foot)
    s_ = np.linspace(0, len(ii) - 1, min(nmax, len(ii))).astype(int)
    ii, jj = ii[s_] - n, jj[s_] - n
    p = np.pad(v, n, constant_values=np.nan)
    rr, cc = np.arange(0, v.shape[0], step), np.arange(0, v.shape[1], step)
    s = p[(rr[:, None] + n)[:, :, None] + ii, (cc[None, :] + n)[:, :, None] + jj].astype("f4")
    cnt = np.isfinite(s).sum(-1)
    s = np.sort(s, axis=-1)
    k0, k1 = np.maximum((cnt - 1) // 2, 0), np.minimum(np.maximum(cnt // 2, 0), s.shape[-1] - 1)
    med = 0.5 * (np.take_along_axis(s, k0[..., None], -1) + np.take_along_axis(s, k1[..., None], -1))[..., 0]
    good = cnt >= frac * len(ii)
    med = np.where(good, med, np.nan)
    if not good.any():
        return np.full(v.shape, np.nan)
    if (~good).any():
        med = med[tuple(ndi.distance_transform_edt(~good, return_distances=False, return_indices=True))]
    RR, CC = np.mgrid[0:v.shape[0], 0:v.shape[1]] / step
    o = ndi.map_coordinates(med, [RR, CC], order=1, mode="nearest")
    g = ndi.map_coordinates(good.astype("f4"), [RR, CC], order=0, mode="nearest") > 0.5
    return np.where(g, o, np.nan)


def robust_fit(d, h, ok):
    r, c = np.mgrid[0:d.shape[0], 0:d.shape[1]]
    X, Y = (c - c.mean()) * PX / 2e4, (r - r.mean()) * PX / 2e4
    H = (h - 4000) / 2000
    A = np.stack([np.ones_like(X), X, Y, H, H * H, X * H, Y * H], -1)
    m = ok.copy()
    for _ in range(5):
        co, *_ = np.linalg.lstsq(A[m][::3], d[m][::3], rcond=None)
        q = d - A @ co
        s = 1.4826 * np.nanmedian(np.abs(q[m] - np.nanmedian(q[m])))
        m = ok & (np.abs(q) < 3 * s)
    return q


def anomaly(p, blind=True, Cmin=None):
    """LOS anomaly, cm per 12 days, positive = away from the satellite (HyP3 phase convention, checked in 10_checks)."""
    T, tr = terrain(), int(p[1:4])
    o = load(p, blind)
    ok = np.isfinite(o["unw"]) & (o["nu"] >= 8) & (o["coh"] >= (Cmin or PAR["Cmin"])) & (T[f"vis{tr}"] >= 0.5)
    d = np.where(ok, o["unw"] * LAM / (4 * np.pi), np.nan)
    q = np.where(ok, robust_fit(d, T["h"], ok), np.nan)
    return (q - ring_median(q)) * 12.0 / days(p), ok


def scatter(a, T):
    v = a[np.isfinite(a) & (T["rgi"] < 0.5)]
    return 1.4826 * np.median(np.abs(v - np.median(v)))


def clusters(a, thr, par=PAR):
    """Same-sign, 8-connected clusters of |a| >= thr with the area, slope and glacier labels of the rule."""
    T, out, lab_all = terrain(), [], np.zeros(a.shape, "i4")
    for sg in (1, -1):
        lab, n = ndi.label(np.nan_to_num(sg * a, nan=-99) >= thr, np.ones((3, 3)))
        if not n:
            continue
        area = ndi.sum(lab > 0, lab, range(1, n + 1)) * KM2
        for i in np.where(area >= par["amin"])[0] + 1:
            q = lab == i
            sl = float(np.median(T["slope"][q]))
            if sl < par["slope"]:
                continue
            g, m = float(T["rgi"][q].mean()), float(np.abs(a[q]).mean())
            k = len(out) + 1
            lab_all[q] = k
            out.append(dict(id=k, sign=sg, area=float(q.sum() * KM2), mean=m, slope=sl, glac=g, is_ice=g >= par["glac"],
                            elev=float(np.median(T["h"][q])), x=float(T["X"][q].mean()), y=float(T["Y"][q].mean()),
                            src=float((q * T["src"]).sum() / T["src"].sum()), score=m * float(np.sqrt(q.sum() * KM2))))
    return out, lab_all


def persist(cur, prev, par=PAR):
    """Mark clusters that overlap >= 30 % with a same-sign cluster of the previous pair."""
    (c, lab), pr = cur, prev
    for k in c:
        k["alarm"] = False
        if pr is None:
            continue
        q = lab == k["id"]
        same = np.isin(pr[1], [j["id"] for j in pr[0] if j["sign"] == k["sign"]])
        k["alarm"] = bool((q & same).sum() >= par["persist"] * q.sum())
    return c


@functools.lru_cache(None)
def matched(track, n=200):
    """For each visible steep cell, its n nearest cells in (elevation/300 m, slope/8 deg, aspect/45 deg) in the same ice class."""
    T = terrain()
    e = (T["slope"] >= 20) & (T[f"vis{track}"] >= 0.5) & (T["h"] > 3000)
    s = 180 / np.pi / 45
    F = np.stack([T["h"] / 300, T["slope"] / 8, np.sin(np.radians(T["asp"])) * s, np.cos(np.radians(T["asp"])) * s, (T["rgi"] >= .5) * 50.0], -1)
    idx = np.flatnonzero(e)
    f = F.reshape(-1, 5)[idx]
    pool = idx[(T["dist"].ravel()[idx] > 5000)]
    _, j = cKDTree(F.reshape(-1, 5)[pool]).query(f, k=n, workers=2)
    return idx, pool[j]


def coh_anomaly(p, blind=True):
    """Cell coherence minus the median of its matched cells in the same pair."""
    o, (idx, nb) = load(p, blind), matched(int(p[1:4]))
    c = np.where(o["n"] >= 8, o["coh"], np.nan).ravel()
    out = np.full(c.shape, np.nan)
    out[idx] = c[idx] - np.nanmedian(load(p, True)["coh"].ravel()[nb], axis=1)
    return out.reshape(o["coh"].shape)
