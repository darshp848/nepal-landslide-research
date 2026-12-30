"""Sub-pixel phase correlation of same-orbit Sentinel-2 pairs (method fixed in optical_test_plan.md)."""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from scipy import ndimage as ndi, fft as sfft
W, MAXS = 32, 8
H = np.outer(np.hanning(W + 1)[:W], np.hanning(W + 1)[:W]).astype("f4")
FY, FX = np.meshgrid(np.fft.fftfreq(W), np.fft.fftfreq(W), indexing="ij")
GW = np.exp(-(FX ** 2 + FY ** 2) / (2 * 0.17 ** 2)).astype("f4")      # damp the noisy highest frequencies


def hp(a):
    a = np.log(np.maximum(a.astype("f4"), 1) + 200)
    return ndi.gaussian_filter(a, 1) - ndi.gaussian_filter(a, 8)


def load(f):
    z = np.load(f); return z["nir"], z["scl"], str(z["t"]), str(z["id"])


def windows(A, js, is_):
    k = np.arange(W) - W // 2
    return A[(js[:, None, None] + k[:, None]), (is_[:, None, None] + k[None, :])]


def cubic(fr):
    """Keys cubic weights for samples at -1, 0, 1, 2 around a fraction fr in [0, 1)."""
    t = np.stack([fr + 1, fr, 1 - fr, 2 - fr], -1)
    return np.where(t <= 1, 1.5 * t ** 3 - 2.5 * t ** 2 + 1, -.5 * t ** 3 + 2.5 * t ** 2 - 4 * t + 2)


def moved(B, js, is_, dy, dx):
    """Windows of B centred dy, dx pixels away from js, is_ (cubic interpolation), so the taper follows the ground."""
    y0, x0 = np.floor(dy).astype(int), np.floor(dx).astype(int); wy, wx = cubic(dy - y0).astype("f4"), cubic(dx - x0).astype("f4")
    k = np.arange(-1, W + 2) - W // 2
    jj = np.clip((js + y0)[:, None] + k, 0, B.shape[0] - 1); ii = np.clip((is_ + x0)[:, None] + k, 0, B.shape[1] - 1)
    w = B[jj[:, :, None], ii[:, None, :]]
    w = sum(w[:, q:q + W, :] * wy[:, q, None, None] for q in range(4))
    return sum(w[:, :, q:q + W] * wx[:, q, None, None] for q in range(4)).astype("f4")


def taper(a):
    m = H / H.sum(); return (a - (a * m).sum((1, 2), keepdims=True)) * H


def peak(Fa, Fb, first):
    X = np.conj(Fa) * Fb; P = X / (np.abs(X) + 1e-9) * GW
    n = len(Fa); f = np.fft.fftfreq(W) * W; lim = MAXS if first else 1
    c = sfft.ifft2(P).real; ok = np.abs(f) <= lim
    q = np.where(ok[None, :, None] & ok[None, None, :], c, -9).reshape(n, -1).argmax(1)
    dy, dx = f[q // W].astype("f8"), f[q % W].astype("f8"); fr = np.fft.fftfreq(W)
    for step, half in ((0.1, 10), (0.02, 6)):                      # matrix DFT around the peak
        o = np.arange(-half, half + 1) * step
        ey = np.exp(2j * np.pi * (dy[:, None] + o)[:, :, None] * fr[None, None]).astype("c8"); ex = np.exp(2j * np.pi * (dx[:, None] + o)[:, :, None] * fr[None, None]).astype("c8")
        s = (ey @ P @ ex.transpose(0, 2, 1)).real; q = s.reshape(n, -1).argmax(1); dy = dy + o[q // len(o)]; dx = dx + o[q % len(o)]
    return dy, dx


def shift(A, B, js, is_, chunk=500):
    """Displacement of B relative to A (metres east, north) and post-shift correlation at window centres js, is_."""
    if len(js) > chunk:
        r = [shift(A, B, js[k:k + chunk], is_[k:k + chunk]) for k in range(0, len(js), chunk)]; return tuple(np.concatenate(q) for q in zip(*r))
    a = taper(windows(A, js, is_)); Fa = sfft.fft2(a); dy = dx = np.zeros(len(js))
    for it in range(4):                                            # re-centre until the residual shift vanishes
        ey, ex = peak(Fa, sfft.fft2(taper(moved(B, js, is_, dy, dx))), it == 0)
        dy, dx = np.clip(dy + ey, -MAXS - 1, MAXS + 1), np.clip(dx + ex, -MAXS - 1, MAXS + 1)
    b = taper(moved(B, js, is_, dy, dx))
    co = (a * b).sum((1, 2)) / (np.sqrt((a ** 2).sum((1, 2)) * (b ** 2).sum((1, 2))) + 1e-9)
    return dx * 10, -dy * 10, co


def ncc0(A, B, js, is_):
    a, b = windows(A, js, is_), windows(B, js, is_); m = (H / H.sum())[None]
    a = (a - (a * m).sum((1, 2), keepdims=True)) * H; b = (b - (b * m).sum((1, 2), keepdims=True)) * H
    return (a * b).sum((1, 2)) / (np.sqrt((a ** 2).sum((1, 2)) * (b ** 2).sum((1, 2))) + 1e-9)


def plane(E, N, d, w=None):
    """Robust plane d = a + b E + c N (iterated 3-MAD clipping)."""
    G = np.c_[np.ones(len(E)), E, N]; k = np.ones(len(E), bool)
    for _ in range(8):
        p = np.linalg.lstsq(G[k], d[k], rcond=None)[0]; r = d - G @ p
        s = 1.4826 * np.median(abs(r[k] - np.median(r[k]))); k = abs(r - np.median(r[k])) < 3 * max(s, .05)
    return p, s
