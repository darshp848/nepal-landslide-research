"""Blind phase rule, version 2: version 1 with five coding faults fixed and no threshold changed.

Fixes (reviewer numbering in notes/codex_01_nisar.md section 6):
 F1 the reference component is the most common non-zero label among usable pixels whose distance to the cluster is 500-1500 m;
    version 1 used a square that included the cluster itself and label 0.
 F2 a pixel is rejected when layover + shadow fraction >= 0.5; version 1 tested the two separately.
 F3 ring coverage (25 %) is counted for every pixel over the whole ring, and the ring median is recomputed from all ring pixels at every
    pixel that could pass the threshold; version 1 interpolated both from a 240 m lattice with 160 samples.
 F4 persistence needs one earlier same-sign cluster that alone covers 30 % of the new one; version 1 added several together.
 F5 terrain is cached under a key that names product frame, window and DEM; version 1 used the track number only.
The module works on any window: it takes arrays and never looks up the scar."""
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

PAR = dict(Cmin=0.35, floor_cm=2.0, k=4.0, amin_km2=0.10, slope=25.0, glac=0.5, r0=500.0, r1=1500.0, ring_min=0.25, persist=0.3)
PX = 80.0
KM2 = PX * PX / 1e6
_n = int(PAR["r1"] // PX) + 1
_i, _j = np.mgrid[-_n:_n + 1, -_n:_n + 1]
_d = np.hypot(_i, _j) * PX
RING = (_d >= PAR["r0"]) & (_d <= PAR["r1"])
RI, RJ = np.where(RING)
RI, RJ = RI - _n, RJ - _n


def coarse_ring_median(v, step=3, nmax=160):
    sel = np.linspace(0, len(RI) - 1, nmax).astype(int)
    ii, jj = RI[sel], RJ[sel]
    p = np.pad(v, _n, constant_values=np.nan)
    rr, cc = np.arange(0, v.shape[0], step), np.arange(0, v.shape[1], step)
    med = np.full((len(rr), len(cc)), np.nan, "f4")
    for a in range(0, len(rr), 40):
        s = p[(rr[a:a + 40, None] + _n)[:, :, None] + ii, (cc[None, :] + _n)[:, :, None] + jj].astype("f4")
        cnt = np.isfinite(s).sum(-1)
        s.sort(axis=-1)
        k0, k1 = np.maximum((cnt - 1) // 2, 0), np.minimum(np.maximum(cnt // 2, 0), nmax - 1)
        m = 0.5 * (np.take_along_axis(s, k0[..., None], -1) + np.take_along_axis(s, k1[..., None], -1))[..., 0]
        med[a:a + 40] = np.where(cnt >= 8, m, np.nan)
    bad = ~np.isfinite(med)
    if bad.all():
        return np.full(v.shape, np.nan)
    if bad.any():
        ix = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
        med = med[tuple(ix)]
    R, C = np.mgrid[0:v.shape[0], 0:v.shape[1]] / step
    return ndi.map_coordinates(med, [R, C], order=1, mode="nearest")


def robust_fit(d, h, ok, x, y):
    X, Y = np.meshgrid((x - x.mean()) / 2e4, (y - y.mean()) / 2e4)
    H = (h - 4000) / 2000
    A = np.stack([np.ones_like(X), X, Y, H, H * H, X * H, Y * H], -1)
    m = ok.copy()
    r = d
    for _ in range(5):
        c, *_ = np.linalg.lstsq(A[m][::3], d[m][::3], rcond=None)
        r = d - A @ c
        s = 1.4826 * np.nanmedian(np.abs(r[m] - np.nanmedian(r[m])))
        m = ok & (np.abs(r) < 3 * s)
    return r


def detect(o, T, par=PAR):
    """o: unwrappedPhase, ionospherePhaseScreen, coherenceMagnitude, connectedComponents, x80, y80, wavelength (m), dt (days).
    T: h, slope, lay, sha, rgi. Returns clusters, label image, anomaly (cm per 12 days), usable mask, threshold, scatter."""
    k12 = 12.0 / o["dt"]
    ph = o["unwrappedPhase"].astype("f8") - np.nan_to_num(o["ionospherePhaseScreen"].astype("f8"))
    d = ph * float(o["wavelength"]) * 100 / (4 * np.pi)
    ok = np.isfinite(d) & (np.nan_to_num(o["coherenceMagnitude"]) >= par["Cmin"]) & (T["lay"] + T["sha"] < 0.5) & (o["unwrappedPhase"] != 0)  # F2
    nul = [], np.zeros(d.shape, "i4"), np.full(d.shape, np.nan), ok, np.nan, np.nan
    if ok.sum() < 3000:
        return nul
    v = np.where(ok, robust_fit(np.where(ok, d, np.nan), T["h"], ok, o["x80"], o["y80"]), np.nan) * k12
    cover = fftconvolve(ok.astype("f8"), RING.astype("f8"), mode="same") / RING.sum()  # F3, exact share per pixel
    good = ok & (cover >= par["ring_min"] - 1e-9)
    a = np.where(good, v - coarse_ring_median(v), np.nan)
    off = good & ~T["rgi"]
    if off.sum() < 1000:
        return nul
    scat = 1.4826 * np.nanmedian(np.abs(a[off]))
    thr = max(par["floor_cm"], par["k"] * scat)
    p = np.pad(v, _n, constant_values=np.nan)
    rr, cc = np.where(np.nan_to_num(np.abs(a)) >= 0.5 * thr)
    for s in range(0, len(rr), 20000):  # F3, full ring at every candidate pixel
        r, c = rr[s:s + 20000], cc[s:s + 20000]
        a[r, c] = v[r, c] - np.nanmedian(p[(r + _n)[:, None] + RI, (c + _n)[:, None] + RJ], axis=1)
    out, lab_all, n0 = [], np.zeros(a.shape, "i4"), 0
    K = o["connectedComponents"]
    for sg in (1, -1):
        lab, n = ndi.label(np.nan_to_num(sg * a, nan=-99) >= thr, np.ones((3, 3)))
        if not n:
            continue
        area = ndi.sum(lab > 0, lab, range(1, n + 1)) * KM2
        for i in np.where(area >= par["amin_km2"])[0] + 1:
            q = lab == i
            sl = float(np.median(T["slope"][q]))
            if sl < par["slope"]:
                continue
            n0 += 1
            lab_all[q] = n0
            r, c = np.where(q)
            r0, r1, c0, c1 = max(r.min() - _n, 0), r.max() + _n + 1, max(c.min() - _n, 0), c.max() + _n + 1
            box = (slice(r0, r1), slice(c0, c1))
            dist = ndi.distance_transform_edt(~q[box]) * PX
            ring = (dist >= par["r0"]) & (dist <= par["r1"]) & ok[box] & (K[box] > 0)  # F1
            maj = int(np.bincount(K[box][ring]).argmax()) if ring.any() else 0
            g = float(T["rgi"][q].mean())
            out.append(dict(id=n0, sign=sg, cells=int(q.sum()), area_km2=float(q.sum() * KM2), mean_cm12=float(np.abs(a[q]).mean()),
                            slope=sl, elev=float(np.median(T["h"][q])), glacier_frac=g, is_glacier=bool(g >= par["glac"]),
                            coh=float(np.median(o["coherenceMagnitude"][q])), unwrap_risk=bool(maj == 0 or (K[q] != maj).mean() > 0.5),
                            row=float(r.mean()), col=float(c.mean()), score=float(np.abs(a[q]).mean() * np.sqrt(q.sum() * KM2))))
    return out, lab_all, a, ok, thr, scat


def persistence(cl, lab, prev_cl, prev_lab, par=PAR):
    """F4: one earlier same-sign cluster must cover at least 30 % of the new cluster on its own."""
    sign = {c["id"]: c["sign"] for c in prev_cl}
    for c in cl:
        q = prev_lab[lab == c["id"]]
        best = max(((q == i).mean() for i in np.unique(q) if i and sign.get(i) == c["sign"]), default=0.0)
        c["persist"] = bool(best >= par["persist"])
