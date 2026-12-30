"""EXPLORATORY test O4 (written 23 Dec 2026 20:15, after O3): could a loss of coherence alone fake the +0.6 m on the source rock?
(a) Speckle only: the broad terrain brightness is removed from each chip (local mean over 7 lines x 25 samples, about 100 x 100 m) before
    correlating. A real shift must stay; a brightness artefact must move or vanish.
(b) Scatter against coherence: far steep rock cut into 5 x 5 cell blocks (400 m); summed-correlation offset of each block against the block's own
    coherence in that pair. Gives the error to expect at the source's low coherence, which the matched controls (still coherent) do not.
Usage: 24_bias_test.py track A:B [A:B ...]"""
import importlib
import sys

import numpy as np
from scipy import ndimage as ndi

import rule
from s1 import D

O = importlib.import_module("07_offsets")
NL, NS, RA, RR = 24, 96, 2, 2
HA, HR = 4 * RA, 14 * RR
T = rule.terrain()
tr = int(sys.argv[1])
W2 = np.outer(np.hanning(NL * RA), np.hanning(NS * RR))
FY, FX = np.fft.fftfreq(NL * RA)[:, None], np.fft.fftfreq(NS * RR)[None]
near = ndi.uniform_filter(T["rgi"].astype("f8"), size=5)
vis, ice, src = T[f"vis{tr}"] >= .5, T["rgi"] >= .5, T["src"] >= .5
lim = (abs(T["X"] - rule.SRC[0]) < 8200) & (abs(T["Y"] - rule.SRC[1]) < 7600)


def spec(c, hp):
    a = np.log(np.abs(O.over(c, RA, RR)) + 1)
    if hp:
        a = a - ndi.uniform_filter(a, (7 * RA, 25 * RR), mode="nearest")
    a = (a - a.mean()) * W2
    return np.fft.fft2(a / np.sqrt((a**2).sum()))


def peak(X, dr):
    c = np.fft.fftshift(np.fft.ifft2(X).real)
    i, j = c.shape[0] // 2, c.shape[1] // 2
    s = c[i - HA:i + HA + 1, j - HR:j + HR + 1]
    i, j = np.unravel_index(np.argmax(s), s.shape)
    v = (s[i, j] - s.mean()) / s.std()
    if j in (0, s.shape[1] - 1):
        return np.nan, v, s[i, j]
    d = 0.5 * (s[i, j - 1] - s[i, j + 1]) / (s[i, j - 1] - 2 * s[i, j] + s[i, j + 1])
    return (j + d - HR) / RR * dr, v, s[i, j]


far = vis & ~ice & (T["slope"] >= 25) & (T["dist"] > 1500) & lim
groups = {"source rock": src & vis & ~ice, "source rock, <10 % ice": src & vis & ~ice & (near < .1), "source ice": src & vis & ice}
blocks = []
for i in range(0, far.shape[0] - 5, 5):
    for j in range(0, far.shape[1] - 5, 5):
        if far[i:i + 5, j:j + 5].sum() >= 15:
            m = np.zeros(far.shape, bool)
            m[i:i + 5, j:j + 5] = far[i:i + 5, j:j + 5]
            blocks.append(m)
need = np.any(list(groups.values()), axis=0) | far
ii, jj = np.where(need)
idx = np.full(need.shape, -1)
idx[ii, jj] = np.arange(len(ii))
X, Y = T["X"][ii, jj], T["Y"][ii, jj]
P = np.stack(O.to_ecef.transform(X, Y, O.height(X, Y)), -1)
print(len(blocks), "blocks,", len(ii), "points")
for pair in sys.argv[2:]:
    da, db = pair.split(":")
    (A, ma, ga), (B, mb, gb) = O.load(tr, da), O.load(tr, db)
    A, B = np.asarray(A), np.asarray(B)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    h = D / "hyp" / f"T{tr:03d}_{da}_{db}.npz"
    coh = None
    if h.exists():
        z = np.load(h)
        k = [n for n in z.files if n.startswith("co")][0]
        coh = z[k] if z[k].shape == need.shape else rule.blk(z[k])
    for hp in (0, 1):
        acc = np.zeros((len(blocks) + len(groups), NL * RA, NS * RR), "c8")
        cnt = np.zeros(len(acc))
        own = [[] for _ in ii]
        for g, m in enumerate(list(groups.values()) + blocks):
            for k in idx[m]:
                own[k].append(g)
        for k in range(len(ii)):
            if not own[k]:
                continue
            ia, ja, ib, jb = (int(round(v[k])) for v in (la, sa, lb, sb))
            a, b = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
            if a is None or b is None:
                continue
            ph = np.exp(2j * np.pi * (FY * ((lb[k] - ib) - (la[k] - ia)) * RA + FX * ((sb[k] - jb) - (sa[k] - ja)) * RR))
            c = (spec(b, hp) * ph * np.conj(spec(a, hp))).astype("c8")
            for g in own[k]:
                acc[g] += c
                cnt[g] += 1
        r = np.array([peak(acc[g] / max(cnt[g], 1), ga.dr) for g in range(len(acc))])
        bl = r[len(groups):]
        md = np.nanmedian(bl[:, 0])
        dev = np.abs(bl[:, 0] - md)
        print(f"T{tr:03d} {pair} {'speckle only' if hp else 'as before'}: scene median {md:+.3f} m")
        cs = [float(np.nanmean(coh[m])) if coh is not None else np.nan for m in groups.values()]
        for nm, v, q in zip(groups, r, cs):
            low = [float(np.nanmean(coh[m])) if coh is not None else np.nan for m in blocks]
            low = np.array(low)
            near_c = np.isfinite(low) & (low <= max(q + .05, np.nanpercentile(low, 10) if np.isfinite(low).any() else 0))
            print(f"   {nm:24s} {v[0] - md:+.3f} m  SNR {v[1]:.1f}  peak {v[2]:.3f}  coherence {q:.2f} | far blocks as incoherent (<= {low[near_c].max() if near_c.any() else np.nan:.2f}):"
                  f" n {int(near_c.sum())}, median |dev| {np.nanmedian(dev[near_c]) if near_c.any() else np.nan:.3f}, 95 % {np.nanpercentile(dev[near_c], 95) if near_c.any() else np.nan:.3f},"
                  f" share >= source {np.nanmean(dev[near_c] >= abs(v[0] - md)) if near_c.any() else np.nan:.3f}")
        # same comparison by peak height, which exists for every pair
        for nm, v in zip(groups, r):
            q = bl[:, 2] <= max(v[2] * 1.15, np.percentile(bl[:, 2], 5))
            print(f"   {nm:24s} far blocks with a peak as low (<= {bl[q, 2].max():.3f}): n {q.sum()}, robust sd {1.4826 * np.nanmedian(dev[q]):.3f}, 95 % {np.nanpercentile(dev[q], 95):.3f},"
                  f" share >= source {np.nanmean(dev[q] >= abs(v[0] - md)):.3f}", flush=True)
