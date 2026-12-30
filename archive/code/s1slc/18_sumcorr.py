"""EXPLORATORY test O2 (borrowed from cryo-EM / ensemble PIV; also Li et al. 2021 for SAR): add up the correlation surfaces of all
visible points inside the outline and pick ONE peak, instead of picking a peak per chip and taking the median.
Runs beside the frozen rule 15_offset_scan.py and does not replace it. Smaller chips (24 x 96) than the frozen rule, no SNR cut.
Usage: 18_sumcorr.py track A:B"""
import csv
import importlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import controls
import rule
from s1 import D

O = importlib.import_module("07_offsets")
NL, NS, RA, RR = 24, 96, 2, 2
HA, HR = 4 * RA, 14 * RR


def surface(A, B, frac):
    a, b = np.log(np.abs(O.over(A, RA, RR)) + 1), np.log(np.abs(O.over(B, RA, RR)) + 1)
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    a, b = (a - a.mean()) * w, (b - b.mean()) * w
    X = np.fft.fft2(b) * np.conj(np.fft.fft2(a)) / np.sqrt((a**2).sum() * (b**2).sum()) / np.sqrt(a.size) * np.sqrt(a.size)
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.fftfreq(a.shape[1])[None]
    X = X * np.exp(2j * np.pi * (fy * frac[0] * RA + fx * frac[1] * RR))  # move the predicted sub-pixel part to zero lag
    c = np.fft.fftshift(np.fft.ifft2(X).real)
    i, j = a.shape[0] // 2, a.shape[1] // 2
    return c[i - HA:i + HA + 1, j - HR:j + HR + 1].astype("f4")


def peak(s, dr):
    i, j = np.unravel_index(np.argmax(s), s.shape)
    if i in (0, s.shape[0] - 1) or j in (0, s.shape[1] - 1):
        return np.nan, np.nan
    d = 0.5 * (s[i, j - 1] - s[i, j + 1]) / (s[i, j - 1] - 2 * s[i, j] + s[i, j + 1])
    return (j + d - HR) / RR * dr, (s[i, j] - s.mean()) / s.std()


if __name__ == "__main__":
    track, (da, db) = int(sys.argv[1]), sys.argv[2].split(":")
    T, t0 = rule.terrain(), time.time()
    A, ma, ga = O.load(track, da)
    B, mb, gb = O.load(track, db)
    A, B = np.asarray(A), np.asarray(B)
    t = controls.table(track)
    need = np.zeros(T["h"].shape, bool)
    lim = (abs(T["X"] - rule.SRC[0]) < 8400) & (abs(T["Y"] - rule.SRC[1]) < 7800)
    pts = [(t["r0"], t["c0"])] + [(i, j) for i, j in zip(t["rr"], t["cc"]) if lim[i - t["h"]:i + t["h"] + 1, j - t["h"]:j + t["h"] + 1].all()]
    for i, j in pts:
        need[i - t["h"]:i + t["h"] + 1, j - t["h"]:j + t["h"] + 1] |= t["m"]
    e = need & (T[f"vis{track}"] >= .5)
    ii, jj = np.where(e)
    P = np.stack(O.to_ecef.transform(T["X"][ii, jj], T["Y"][ii, jj], O.height(T["X"][ii, jj], T["Y"][ii, jj])), -1)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    S = np.full((len(ii), 2 * HA + 1, 2 * HR + 1), np.nan, "f4")

    def work(k):
        ia, ja, ib, jb = (int(round(v[k])) for v in (la, sa, lb, sb))
        ca, cb = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
        if ca is not None and cb is not None:
            S[k] = surface(ca, cb, ((lb[k] - ib) - (la[k] - ia), (sb[k] - jb) - (sa[k] - ja)))

    with ThreadPoolExecutor(2) as ex:
        list(ex.map(work, range(len(ii)), chunksize=64))
    idx = np.full(e.shape, -1)
    idx[ii, jj] = np.arange(len(ii))
    ice = T["rgi"] >= .5
    r = dict(pair=f"T{track:03d}_{da}_{db}")
    for part in ("all", "rock", "ice"):
        v = []
        for i, j in pts:
            sl = (slice(i - t["h"], i + t["h"] + 1), slice(j - t["h"], j + t["h"] + 1))
            m = t["m"] & (idx[sl] >= 0)
            if part != "all":
                m &= ice[sl] == (part == "ice")
            k = idx[sl][m]
            k = k[np.isfinite(S[k, 0, 0])]
            v.append(peak(S[k].mean(0), ga.dr) if len(k) >= 15 else (np.nan, np.nan))
        v = np.array(v)
        c = v[1:, 0][np.isfinite(v[1:, 0])]
        md = np.median(c) if len(c) else np.nan
        sd = 1.4826 * np.median(np.abs(c - md)) if len(c) > 5 else np.nan
        r.update({f"{part}_m": round(float(v[0, 0] - md), 3), f"{part}_sd": round(float(sd), 3), f"{part}_snr": round(float(v[0, 1]), 1), f"{part}_n": len(c)})
    print(r, f"{time.time() - t0:.0f} s")
    fn = D / "sumcorr.csv"
    new = not fn.exists()
    with open(fn, "a", newline="") as f:
        w = csv.DictWriter(f, r.keys())
        if new:
            w.writeheader()
        w.writerow(r)
