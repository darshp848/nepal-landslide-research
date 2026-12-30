"""The blind detection rule. Parameters live in PAR and are frozen in notes/nisar.md section 2b."""
import functools
import os

import numpy as np
from scipy import ndimage as ndi

import lib

PAR = dict(Cmin=0.35, floor_cm=2.0, k=4.0, amin_km2=0.10, slope=25.0, glac=0.5, r0=500.0, r1=1500.0, ring_min=0.25,
           persist=0.3, acc_ratio=1.5, acc_se=2.0)
PX = 80.0
KM2 = PX * PX / 1e6


@functools.lru_cache(None)
def terrain(track, f):
    fn = f"{lib.D}/terrain_{track}.npz"
    if os.path.exists(fn):
        z = np.load(fn)
        return {k: z[k] for k in z.files}
    o = np.load(f)
    x, y = o["x80"], o["y80"]
    q = {k: o[k] for k in o.files if k.startswith("rg_")}
    q.update(x80=x, y80=y)
    h, _, _ = lib.dem_on(x, y, smooth=1.0)
    slope, asp, gx, gy = lib.slope_aspect(h, PX)
    lx, ly, lz, inc = lib.los(q)
    lay, sha = lib.layover_shadow(x, y, lx, ly, inc)
    T = dict(h=h, slope=slope, asp=asp, gx=gx, gy=gy, lx=lx, ly=ly, lz=lz, inc=inc, lay=lay, sha=sha,
                rgi=lib.rgi_mask(x, y))
    with open(fn + ".part", "wb") as g:
        np.savez_compressed(g, **T)
    os.replace(fn + ".part", fn)
    return T


def ring_offsets(r0, r1):
    n = int(r1 // PX) + 1
    i, j = np.mgrid[-n:n + 1, -n:n + 1]
    d = np.hypot(i, j) * PX
    return (d >= r0) & (d <= r1)


def ring_median(v, foot, frac, step=3, nmax=160):
    """Median of finite values in the ring, evaluated every 240 m from about 160 evenly spread ring pixels, then interpolated."""
    n = foot.shape[0] // 2
    ii, jj = np.where(foot)
    sel = np.linspace(0, len(ii) - 1, min(nmax, len(ii))).astype(int)
    ii, jj = ii[sel] - n, jj[sel] - n
    p = np.pad(v, n, constant_values=np.nan)
    rr, cc = np.arange(0, v.shape[0], step), np.arange(0, v.shape[1], step)
    s = p[(rr[:, None] + n)[:, :, None] + ii, (cc[None, :] + n)[:, :, None] + jj].astype("f4")
    cnt = np.isfinite(s).sum(-1)
    s = np.sort(s, axis=-1)  # NaN sorts last
    k0, k1 = np.maximum((cnt - 1) // 2, 0), np.maximum(cnt // 2, 0)
    med = 0.5 * (np.take_along_axis(s, k0[..., None], -1) + np.take_along_axis(s, np.minimum(k1, s.shape[-1] - 1)[..., None], -1))[..., 0]
    good = cnt >= frac * len(ii)
    med = np.where(good, med, np.nan)
    ix = ndi.distance_transform_edt(~good, return_distances=False, return_indices=True) if (~good).any() else None
    filled = med[tuple(ix)] if ix is not None else med
    R, C = np.mgrid[0:v.shape[0], 0:v.shape[1]] / step
    out = ndi.map_coordinates(filled, [R, C], order=1, mode="nearest")
    g = ndi.map_coordinates(good.astype("f4"), [R, C], order=0, mode="nearest") > 0.5
    return np.where(g, out, np.nan)


def robust_fit(d, h, ok, x, y):
    """Remove plane + quadratic height trend with iterative 3-sigma clipping."""
    X, Y = np.meshgrid((x - x.mean()) / 2e4, (y - y.mean()) / 2e4)
    H = (h - 4000) / 2000
    A = np.stack([np.ones_like(X), X, Y, H, H * H, X * H, Y * H], -1)
    m = ok.copy()
    for _ in range(5):
        c, *_ = np.linalg.lstsq(A[m][::3], d[m][::3], rcond=None)
        r = d - A @ c
        s = 1.4826 * np.nanmedian(np.abs(r[m] - np.nanmedian(r[m])))
        m = ok & (np.abs(r) < 3 * s)
    return r


def anomaly(o, T, par=PAR, use_tropo=False):
    """LOS motion in cm per 12 days relative to the ring, plus the usable mask."""
    lam = float(o["wavelength"]) * 100
    ph = o["unwrappedPhase"].astype("f8")
    iono = np.nan_to_num(o["ionospherePhaseScreen"].astype("f8"))
    ph = ph - iono
    if use_tropo:
        ph = ph - lib.tropo(o, T["h"])
    d = ph * lam / (4 * np.pi)
    ok = np.isfinite(d) & (o["coherenceMagnitude"] >= par["Cmin"]) & (T["lay"] < 0.5) & (T["sha"] < 0.5) & (o["unwrappedPhase"] != 0)
    r = robust_fit(np.where(ok, d, np.nan), T["h"], ok, o["x80"], o["y80"])
    v = np.where(ok, r, np.nan)
    a = v - ring_median(v, ring_offsets(par["r0"], par["r1"]), par["ring_min"])
    return a * 12.0 / o["dt"], ok, r * 12.0 / o["dt"]


def clusters(a, T, thr, par=PAR):
    out = []
    lab_all = np.zeros(a.shape, "i4")
    n0 = 0
    for sg in (1, -1):
        m = np.nan_to_num(sg * a, nan=-9) >= thr
        lab, n = ndi.label(m, np.ones((3, 3)))
        if not n:
            continue
        area = ndi.sum(m, lab, range(1, n + 1)) * KM2
        for i in np.where(area >= par["amin_km2"])[0] + 1:
            q = lab == i
            sl = np.median(T["slope"][q])
            if sl < par["slope"]:
                continue
            n0 += 1
            lab_all[q] = n0
            rr, cc = np.where(q)
            g = float(T["rgi"][q].mean())
            out.append(dict(id=n0, sign=sg, area_km2=q.sum() * KM2, mean_cm12=float(np.abs(a[q]).mean()),
                            peak_cm12=float(np.percentile(np.abs(a[q]), 95)), slope=float(sl), glacier_frac=g,
                            is_glacier=g >= par["glac"], elev=float(np.median(T["h"][q])),
                            row=float(rr.mean()), col=float(cc.mean()),
                            score=float(np.abs(a[q]).mean() * np.sqrt(q.sum() * KM2))))
    return out, lab_all
