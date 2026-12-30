"""Full-resolution offset tracking between two cropped bursts, on ground points, relative to the orbit/DEM prediction.

At each ground point both SLCs are cut around their own predicted (line, sample), the amplitudes are cross-correlated
(oversampled by FFT zero-padding of the detected image pair), and the peak shift is the offset not explained by geometry.
Usage: 07_offsets.py track dateA dateB [...more pairs as A:B]   Positive range offset = away from the satellite."""
import json
import pathlib
import sys

import numpy as np
from pyproj import Transformer

from s1 import D, Geo, height

to_ecef = Transformer.from_crs(32645, 4978, always_xy=True)
STEP = 100.0
OVR, OVA = 2, 2            # oversampling of the complex data before detection
CORR_UP = 16               # upsampling of the correlation peak


def load(track, date):
    p = D / "crops" / f"T{track:03d}_{date}.npy"
    m = json.load(open(p.with_suffix(".json")))
    return np.load(p, mmap_mode="r"), m, Geo(m)


def chip(a, m, g, li, si, nl, ns):
    """Complex chip of nl x ns centred on integer (li, si) of the full burst, deramped in azimuth."""
    l0, s0 = li - nl // 2 - m["l0"], si - ns // 2 - m["s0"]
    if l0 < 0 or s0 < 0 or l0 + nl > a.shape[0] or s0 + ns > a.shape[1]:
        return None
    c = a[l0:l0 + nl, s0:s0 + ns].astype("f4")
    c = c[..., 0] + 1j * c[..., 1]
    L, S = np.mgrid[li - nl // 2:li - nl // 2 + nl, si - ns // 2:si - ns // 2 + ns]
    ph = g.ramp(L.astype("f8"), S.astype("f8"))
    return c * np.exp(1j * (ph - ph[nl // 2, ns // 2]))


def over(c, ra, rr):
    """FFT zero-pad oversampling, spectrum centred first (azimuth centroid is already near zero after deramping)."""
    n, m = c.shape
    F = np.fft.fftshift(np.fft.fft2(c))
    G = np.zeros((n * ra, m * rr), "c8")
    a, b = (n * ra - n) // 2, (m * rr - m) // 2
    G[a:a + n, b:b + m] = F
    return np.fft.ifft2(np.fft.ifftshift(G))


def shift(A, B, frac):
    """Shift of B relative to A in input pixels, from normalised amplitude correlation; frac = predicted sub-pixel part."""
    a, b = np.abs(over(A, OVA, OVR)), np.abs(over(B, OVA, OVR))
    a, b = np.log(a + 1), np.log(b + 1)
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    a, b = (a - a.mean()) * w, (b - b.mean()) * w
    X = np.fft.fft2(b) * np.conj(np.fft.fft2(a))
    cc = np.fft.fftshift(np.fft.ifft2(X).real) / np.sqrt((a**2).sum() * (b**2).sum())
    ci, cj = cc.shape[0] // 2, cc.shape[1] // 2
    ha, hr = 5 * OVA, 14 * OVR  # search +-5 lines (70 m), +-14 samples (33 m slant)
    win = cc[ci - ha:ci + ha + 1, cj - hr:cj + hr + 1]
    i, j = np.unravel_index(np.argmax(win), win.shape)
    pk = win[i, j]
    snr = (pk - win.mean()) / win.std()
    if i in (0, 2 * ha) or j in (0, 2 * hr):
        return np.nan, np.nan, pk, snr
    # quadratic-surface refinement on a 3x3 patch
    p = win[i - 1:i + 2, j - 1:j + 2]
    di = 0.5 * (p[0, 1] - p[2, 1]) / (p[0, 1] - 2 * p[1, 1] + p[2, 1])
    dj = 0.5 * (p[1, 0] - p[1, 2]) / (p[1, 0] - 2 * p[1, 1] + p[1, 2])
    return (i + di - ha) / OVA - frac[0], (j + dj - hr) / OVR - frac[1], pk, snr


def run(track, da, db, nl=48, ns=192, step=STEP, box=(349500, 361500, 3125000, 3136000)):
    out = D / "offsets" / f"T{track:03d}_{da}_{db}_{nl}x{ns}.npz"
    if out.exists():
        return out
    out.parent.mkdir(exist_ok=True)
    A, ma, ga = load(track, da)
    B, mb, gb = load(track, db)
    X, Y = np.meshgrid(np.arange(box[0], box[1], step), np.arange(box[3], box[2], -step))
    H = height(X.ravel(), Y.ravel()).reshape(X.shape)
    P = np.stack(to_ecef.transform(X, Y, H), -1)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    res = np.full(X.shape + (4,), np.nan, "f4")
    for k in np.ndindex(X.shape):
        ia, ja = int(round(la[k])), int(round(sa[k]))
        ib, jb = int(round(lb[k])), int(round(sb[k]))
        ca, cb = chip(A, ma, ga, ia, ja, nl, ns), chip(B, mb, gb, ib, jb, nl, ns)
        if ca is None or cb is None:
            continue
        fr = ((lb[k] - ib) - (la[k] - ia), (sb[k] - jb) - (sa[k] - ja))
        res[k] = shift(ca, cb, fr)
    v = np.linalg.norm(ga.df(ma["burst"]["t"] + 1.5)) * 0.90  # ground speed factor for a 700 km orbit
    tmp = out.with_suffix(".part.npz")
    np.savez_compressed(tmp, X=X, Y=Y, H=H, az_m=res[..., 0] * ma["dta"] * v, rg_m=res[..., 1] * ga.dr, peak=res[..., 2], snr=res[..., 3])
    tmp.replace(out)
    r = res[..., 1] * ga.dr
    far = np.hypot(X - 355364, Y - 3130032) > 5000
    ok = far & np.isfinite(r) & (res[..., 3] > 6)
    md = np.median(r[ok])
    print(f"T{track} {da}-{db} n={ok.sum()} of {far.sum()} (source blanked): range bias {md:+.2f} m, robust scatter "
          f"{1.4826 * np.median(np.abs(r[ok] - md)):.3f} m; peak corr median {np.nanmedian(res[..., 2][far]):.2f}", flush=True)
    return out


if __name__ == "__main__":
    t = int(sys.argv[1])
    for p in sys.argv[2:]:
        a, b = p.split(":")
        run(t, a, b)
