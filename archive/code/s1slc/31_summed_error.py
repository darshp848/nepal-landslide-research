"""Error of the SUMMED method itself, asked for by the review: copies of the source outline moved to terrain-matched ground (controls.py: elevation,
slope, aspect, visibility, ice share), rock cells only, same speckle-only summed correlation as 25_equal_test.py, in long pairs where rock has really
decorrelated and in the 12-day pair in question. Known shifts of 0, +0.30 and +0.60 m are added to the later chips.
The outlines are assumed not to move; slow real motion there would make the error look larger, not smaller.
Usage: 31_summed_error.py track A:B [A:B ...]     appends to summed_error.csv"""
import csv
import importlib
import sys

import numpy as np
from scipy import ndimage as ndi

import controls
import rule
from s1 import D

O = importlib.import_module("07_offsets")
T = rule.terrain()
tr = int(sys.argv[1])
NL, NS, RA, RR = 24, 96, 2, 2
HA, HR = 4 * RA, 14 * RR
W2 = np.outer(np.hanning(NL * RA), np.hanning(NS * RR))
FY, FX = np.fft.fftfreq(NL * RA)[:, None], np.fft.fftfreq(NS * RR)[None]
SH = (0.0, 0.3, 0.6)
rock = (T[f"vis{tr}"] >= .5) & (T["rgi"] < .5)
lim = (abs(T["X"] - rule.SRC[0]) < 8200) & (abs(T["Y"] - rule.SRC[1]) < 7600)
t = controls.table(tr)
h = t["h"]
masks = []
for i, j in [(t["r0"], t["c0"])] + list(zip(t["rr"], t["cc"])):
    m = np.zeros(rock.shape, bool)
    m[i - h:i + h + 1, j - h:j + h + 1] = t["m"]
    m &= rock
    if m.sum() >= 30 and lim[m].all():
        masks.append(m)
ii, jj = np.where(np.any(masks, axis=0))
lab = np.full(rock.shape, -1)
lab[ii, jj] = np.arange(len(ii))
own = [lab[m] for m in masks]
P = np.stack(O.to_ecef.transform(T["X"][ii, jj], T["Y"][ii, jj], O.height(T["X"][ii, jj], T["Y"][ii, jj])), -1)


def spec(c):
    a = np.log(np.abs(O.over(c, RA, RR)) + 1)
    a = a - ndi.uniform_filter(a, (7 * RA, 25 * RR), mode="nearest")
    a = (a - a.mean()) * W2
    return np.fft.fft2(a / np.sqrt((a**2).sum()))


def peak(s, dr):
    i, j = np.unravel_index(np.argmax(s), s.shape)
    if j in (0, s.shape[1] - 1):
        return np.nan, s[i, j]
    d = 0.5 * (s[i, j - 1] - s[i, j + 1]) / (s[i, j - 1] - 2 * s[i, j] + s[i, j + 1])
    return (j + d - HR) / RR * dr, s[i, j]


print(f"T{tr:03d}: {len(masks) - 1} moved outlines, {len(ii)} points")
for pair in sys.argv[2:]:
    da, db = pair.split(":")
    (A, ma, ga), (B, mb, gb) = O.load(tr, da), O.load(tr, db)
    A, B = np.asarray(A), np.asarray(B)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    S = np.full((len(SH), len(ii), 2 * HA + 1, 2 * HR + 1), np.nan, "f4")
    f = np.fft.fftfreq(NS)
    for k in range(len(ii)):
        ia, ja, ib, jb = (int(round(v[k])) for v in (la, sa, lb, sb))
        a, b = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
        if a is None or b is None:
            continue
        X = np.exp(2j * np.pi * (FY * ((lb[k] - ib) - (la[k] - ia)) * RA + FX * ((sb[k] - jb) - (sa[k] - ja)) * RR)) * np.conj(spec(a))
        for n, d in enumerate(SH):
            bb = b if d == 0 else np.fft.ifft(np.fft.fft(b, axis=1) * np.exp(-2j * np.pi * f * d / ga.dr), axis=1)
            c = np.fft.fftshift(np.fft.ifft2(spec(bb) * X).real)
            i, j = c.shape[0] // 2, c.shape[1] // 2
            S[n, k] = c[i - HA:i + HA + 1, j - HR:j + HR + 1]
    R = np.array([[peak(np.nanmean(S[n][q], 0), ga.dr) for q in own] for n in range(len(SH))])  # shift, outline, (offset, peak)
    base = np.nanmedian(R[0, 1:, 0])
    R[..., 0] -= base
    np.savez_compressed(D / "equal" / f"err_T{tr:03d}_{da}_{db}.npz", R=R)
    print(f"{pair} ({rule.days(f'T{tr:03d}_{da}_{db}')} days): source rock {R[0, 0, 0]:+.3f} m, peak {R[0, 0, 1]:.3f}; outline peaks median {np.median(R[0, 1:, 1]):.3f}")
    for nm, q in (("all outlines", np.ones(len(masks) - 1, bool)), ("match as weak as 0.24", R[0, 1:, 1] <= .24), ("match 0.10 to 0.24", (R[0, 1:, 1] <= .24) & (R[0, 1:, 1] >= .10))):
        if q.sum() < 5:
            print(f"   {nm}: only {q.sum()}")
            continue
        v = R[:, 1:, 0][:, q]
        r = dict(track=tr, pair=pair, group=nm, outlines=int(q.sum()), sd0=round(1.4826 * float(np.nanmedian(np.abs(v[0] - np.nanmedian(v[0])))), 3),
                 p95=round(float(np.nanpercentile(np.abs(v[0]), 95)), 3), share_060=round(float(np.nanmean(np.abs(v[0]) >= .6)), 3), lost=int(np.isnan(v[0]).sum()))
        for n in (1, 2):
            e = v[n] - v[0]
            r[f"back_{SH[n]:.1f}"], r[f"back_{SH[n]:.1f}_p5"], r[f"back_{SH[n]:.1f}_p95"] = (round(float(x), 3) for x in (np.nanmedian(e), *np.nanpercentile(e, [5, 95])))
        print("  ", r, flush=True)
        fn = D / "summed_error.csv"
        new = not fn.exists()
        with open(fn, "a", newline="") as g:
            w = csv.DictWriter(g, r.keys())
            if new:
                w.writeheader()
            w.writerow(r)
