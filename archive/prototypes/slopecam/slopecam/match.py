"""Image matching. Nothing here is a new idea; what comes from where:

- `optical_match`: from PyTrx (https://github.com/PennyHow/PyTrx, commit aa699f0, Velocity.py `opticalMatch`), MIT licence,
  Copyright (c) 2020 Penelope How, Nicholas R. Hulton and Lynne Buie. Licence text: THIRD_PARTY.md. Printing removed.
- `ncc_match`: the step in PyTrx `templateMatch` (OpenCV normalised cross-correlation), with a parabola for the part of a pixel.
  PyTrx uses scipy.interpolate.interp2d there, which newer SciPy versions no longer have.
- `Spectral.spectra`: the orientation filter of ImGRAFT templatematch.m (method 'OC'), permissive licence, Messerli and Grinsted 2015,
  doi 10.5194/gi-4-23-2015.
- Adding the correlations of many patches before looking for the peak is "ensemble correlation" from fluid mechanics
  (Meinhart, Wereley and Santiago 2000, doi 10.1115/1.483256). The tracker uses it to find turns of the camera and lost zones.
"""
import cv2
import numpy as np
import scipy.fft as sf


def optical_match(i0, i1, p0, winsize=(25, 25), back_thresh=1.0):
    """PyTrx: Lucas-Kanade forward and backward. Returns end points and which of them came back to the start."""
    lk = dict(winSize=winsize, maxLevel=2, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03))
    p1, _, _ = cv2.calcOpticalFlowPyrLK(i0, i1, p0, None, **lk)
    p0r, _, _ = cv2.calcOpticalFlowPyrLK(i1, i0, p1, None, **lk)
    d = np.sqrt(((p0 - p0r) ** 2).reshape(-1, 2).sum(1))
    return p1.reshape(-1, 2), d < back_thresh


def ncc_match(a, b, search):
    """Shift of b against a, both square and equally large; the middle of a is looked for in b."""
    s = search
    r = cv2.matchTemplate(b.astype(np.float32), a[s:-s, s:-s].astype(np.float32), cv2.TM_CCOEFF_NORMED)
    _, v, _, (x, y) = cv2.minMaxLoc(r)
    if not (0 < x < 2 * s and 0 < y < 2 * s):
        return np.nan, np.nan, v

    def sub(m, c, p):
        q = m - 2 * c + p
        return 0.0 if q == 0 else 0.5 * (m - p) / q
    return x - s + sub(r[y, x - 1], r[y, x], r[y, x + 1]), y - s + sub(r[y - 1, x], r[y, x], r[y + 1, x]), v


class Spectral:
    """Batches of square patches: orientation images, their spectra, and the peak of summed correlations."""

    def __init__(self, n, sigma=0.9, orientation=True):
        self.n, self.sigma, self.orientation = n, sigma, orientation
        w = np.hanning(n + 2)[1:-1]
        self.w = np.outer(w, w).astype(np.float32)
        k = 2 * np.pi * sf.fftfreq(n)
        self.ky, self.kx = [q.astype(np.float32) for q in np.meshgrid(k, k, indexing="ij")]
        self.low = np.exp(-(self.kx ** 2 + self.ky ** 2) * sigma ** 2 / 2).astype(np.float32)
        self.freq = k.astype(np.float32)

    def spectra(self, p):
        """p: (m, n, n) -> unit-energy spectra (m, n, n)"""
        p = np.asarray(p, np.float32)
        if self.orientation:
            gx = np.zeros_like(p); gy = np.zeros_like(p)
            gx[:, :, 1:-1] = p[:, :, 2:] - p[:, :, :-2]
            gy[:, 1:-1] = p[:, 2:] - p[:, :-2]
            z = gx + 1j * gy
            z /= np.maximum(np.abs(z), 1e-6)
        else:
            z = p - p.mean((1, 2), keepdims=True)
        f = sf.fft2(z * self.w, axes=(1, 2)) * self.low
        return (f / np.sqrt((np.abs(f) ** 2).sum((1, 2), keepdims=True) + 1e-12)).astype(np.complex64)

    def shift_phase(self, d):
        """Factor that takes out shifts d (m, 2) from cross spectra."""
        ex = np.exp(1j * np.asarray(d)[:, :1] * self.freq)
        ey = np.exp(1j * np.asarray(d)[:, 1:] * self.freq)
        return ey[:, :, None] * ex[:, None, :]

    def peak(self, c, search):
        """c: (m, n, n) cross spectra conj(A)*B. Returns shifts (m, 2) and peak heights (1 = identical)."""
        n = self.n
        r = sf.ifft2(c, axes=(1, 2)).real * n * n
        i = np.r_[0:search + 1, n - search:n]
        s = r[:, i][:, :, i]
        j = s.reshape(len(s), -1).argmax(1)
        off = np.where(i > n // 2, i - n, i)
        x, y = off[j % len(i)].astype(float), off[j // len(i)].astype(float)
        kx, ky = self.freq[None, :], self.freq[None, :]
        # Newton steps on the exactly interpolated correlation: no pull towards whole pixels
        for _ in range(4):
            ex, ey = np.exp(1j * x[:, None] * kx), np.exp(1j * y[:, None] * ky)
            t = np.stack([ex, ex * kx, ex * kx ** 2], 2)          # m, n, 3
            q = np.matmul(c, t)                                   # sum over kx -> m, n(ky), 3
            e = [np.einsum("mk,mka->ma", ey * ky ** a, q) for a in range(3)]
            g = np.stack([-e[0][:, 1].imag, -e[1][:, 0].imag], 1)
            hxx, hyy, hxy = -e[0][:, 2].real, -e[2][:, 0].real, -e[1][:, 1].real
            det = hxx * hyy - hxy ** 2
            det = np.where(np.abs(det) < 1e-12, 1e-12, det)
            dx = -(hyy * g[:, 0] - hxy * g[:, 1]) / det
            dy = -(hxx * g[:, 1] - hxy * g[:, 0]) / det
            x += np.clip(dx, -0.5, 0.5)
            y += np.clip(dy, -0.5, 0.5)
        ex, ey = np.exp(1j * x[:, None] * kx), np.exp(1j * y[:, None] * ky)
        v = np.einsum("mk,mkj,mj->m", ey, c, ex).real
        bad = (np.abs(x) > search + 1) | (np.abs(y) > search + 1)
        return np.where(bad[:, None], np.nan, np.stack([x, y], 1)), np.where(bad, 0, v)
