"""EXPLORATORY test O5 (written 23 Dec 2026 20:2x, after O4): same-size areas, same method, same demands as the source rock.
Speckle-only summed correlation (24_bias_test.py, hp = 1). Areas: 8 x 8 cells (640 m), stride 4, >= 40 visible steep far-rock cells
(the source rock has 54). For every area and pair: offset, SNR, peak, and the offsets of its four halves (west, east, low, high).
Step 1: 25_equal_test.py track A:B      one pair per run, saves equal/T???_A_B.npz
Step 2: 25_equal_test.py track summary A:B [A:B ...]   (time order; the last one is the pair in question)"""
import importlib
import sys

import numpy as np
from scipy import ndimage as ndi

import rule
from s1 import D

T = rule.terrain()
tr = int(sys.argv[1])
vis, ice, src = T[f"vis{tr}"] >= .5, T["rgi"] >= .5, T["src"] >= .5
lim = (abs(T["X"] - rule.SRC[0]) < 8200) & (abs(T["Y"] - rule.SRC[1]) < 7600)
far = vis & ~ice & (T["slope"] >= 25) & (T["dist"] > 1500) & lim
areas = [src & vis & ~ice, src & vis & ice]
for i in range(0, far.shape[0] - 8, 4):
    for j in range(0, far.shape[1] - 8, 4):
        if far[i:i + 8, j:j + 8].sum() >= 40:
            m = np.zeros(far.shape, bool)
            m[i:i + 8, j:j + 8] = far[i:i + 8, j:j + 8]
            areas.append(m)
(D / "equal").mkdir(exist_ok=True)
fn = lambda p: D / "equal" / f"T{tr:03d}_{p.replace(':', '_')}.npz"  # noqa: E731


def split(m):
    x, h = T["X"], T["h"]
    a, b = np.median(x[m]), np.median(h[m])
    return [m, m & (x < a), m & (x >= a), m & (h < b), m & (h >= b)]


def step1(pair):
    O = importlib.import_module("07_offsets")
    NL, NS, RA, RR = 24, 96, 2, 2
    HA, HR = 4 * RA, 14 * RR
    W2 = np.outer(np.hanning(NL * RA), np.hanning(NS * RR))
    FY, FX = np.fft.fftfreq(NL * RA)[:, None], np.fft.fftfreq(NS * RR)[None]

    def spec(c):
        a = np.log(np.abs(O.over(c, RA, RR)) + 1)
        a = a - ndi.uniform_filter(a, (7 * RA, 25 * RR), mode="nearest")
        a = (a - a.mean()) * W2
        return np.fft.fft2(a / np.sqrt((a**2).sum()))

    def peak(s, dr):
        i, j = np.unravel_index(np.argmax(s), s.shape)
        v = (s[i, j] - s.mean()) / s.std()
        if j in (0, s.shape[1] - 1):
            return np.nan, v, s[i, j]
        d = 0.5 * (s[i, j - 1] - s[i, j + 1]) / (s[i, j - 1] - 2 * s[i, j] + s[i, j + 1])
        return (j + d - HR) / RR * dr, v, s[i, j]

    da, db = pair.split(":")
    (A, ma, ga), (B, mb, gb) = O.load(tr, da), O.load(tr, db)
    A, B = np.asarray(A), np.asarray(B)
    ii, jj = np.where(np.any(areas, axis=0))
    X, Y = T["X"][ii, jj], T["Y"][ii, jj]
    P = np.stack(O.to_ecef.transform(X, Y, O.height(X, Y)), -1)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    S = np.full(far.shape + (2 * HA + 1, 2 * HR + 1), np.nan, "f4")
    for k in range(len(ii)):
        ia, ja, ib, jb = (int(round(v[k])) for v in (la, sa, lb, sb))
        a, b = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
        if a is None or b is None:
            continue
        ph = np.exp(2j * np.pi * (FY * ((lb[k] - ib) - (la[k] - ia)) * RA + FX * ((sb[k] - jb) - (sa[k] - ja)) * RR))
        c = np.fft.fftshift(np.fft.ifft2(spec(b) * ph * np.conj(spec(a))).real)
        i, j = c.shape[0] // 2, c.shape[1] // 2
        S[ii[k], jj[k]] = c[i - HA:i + HA + 1, j - HR:j + HR + 1]
    R = np.array([[peak(np.nanmean(S[q], 0), ga.dr) for q in split(m)] for m in areas])
    np.savez_compressed(fn(pair), R=R)
    print(fn(pair).name, len(areas) - 2, "areas; source rock", R[0, :, 0].round(3), "SNR", R[0, 0, 1].round(1))


if sys.argv[2] != "summary":
    for p in sys.argv[2:]:
        step1(p)
    raise SystemExit
pairs = sys.argv[3:]
for p in pairs:
    if not fn(p).exists():
        step1(p)
Z = np.array([np.load(fn(p))["R"] for p in pairs])  # pair, area, half, (offset, snr, peak)
Z[..., 0] -= np.nanmedian(Z[:, 2:, 0, 0], 1)[:, None, None]
v, sp, pk = Z[:, :, 0, 0], np.nanmax(Z[:, :, 1:, 0], 2) - np.nanmin(Z[:, :, 1:, 0], 2), Z[:, :, 0, 2]
print(f"{v.shape[1] - 2} areas (overlapping; about {(v.shape[1] - 2) / 4:.0f} independent)")
for i, p in enumerate(pairs):
    c = v[i, 2:]
    low = pk[i, 2:] <= 1.15 * pk[i, 0]
    print(f"{p}: rock {v[i, 0]:+.3f} (halves spread {sp[i, 0]:.2f}, SNR {Z[i, 0, 0, 1]:.1f}, peak {pk[i, 0]:.3f})  ice {v[i, 1]:+.2f}  | areas: robust sd {1.4826 * np.nanmedian(abs(c)):.3f}, "
          f"95 % {np.nanpercentile(abs(c), 95):.2f}, share >= rock {np.nanmean(abs(c) >= abs(v[i, 0])):.3f} | peak as low: n {low.sum()}, robust sd {1.4826 * np.nanmedian(abs(c[low])):.3f}, "
          f"share >= rock {np.nanmean(abs(c[low]) >= abs(v[i, 0])):.3f}")
L, c = len(pairs) - 1, v[:, 2:]
big = abs(c[L]) >= .9 * abs(v[L, 0])
agree = sp[L, 2:] <= max(.3, 1.5 * sp[L, 0])
quiet = np.all(abs(c[:L - 1]) <= .15, 0)
same = (np.sign(c[L - 1]) == np.sign(c[L])) & (abs(c[L - 1]) >= .08)
for nm, q in (("as large in the last pair", big), ("... and the four halves agree", big & agree), ("... and quiet (<= 0.15 m) in all pairs before the last two", big & agree & quiet),
              ("... and >= 0.08 m the same way in the pair before", big & agree & quiet & same)):
    w = np.where(q)[0]
    print(f"{nm}: {q.sum()} of {len(q)} areas", [f"{x:+.2f}" for x in c[L, w][:12]])
print("source rock itself: halves agree", bool(sp[L, 0] <= .3), "quiet before", bool(np.all(abs(v[:L - 1, 0]) <= .15)), v[:, 0].round(3))
