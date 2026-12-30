"""Offset maps on the 80 m cell grid: every visible steep cell within 1.2 km of the source, every second one elsewhere in the crop.
Same correlator as 07_offsets.py; the pair is read once and the work is shared by 2 threads.
Also --inject d: adds a known range shift of d metres to the secondary at every point, as a check of bias and sensitivity.
Usage: 13_offmap.py track A:B [inject_m]     Output offmap/T???_A_B[_inj].npz"""
import importlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import rule
from s1 import D

O = importlib.import_module("07_offsets")
NL, NS = 48, 192


def main(track, pair, inject=0.0):
    da, db = pair.split(":")
    out = D / "offmap" / f"T{track:03d}_{da}_{db}{f'_inj{inject:g}' if inject else ''}.npz"
    if out.exists():
        return
    out.parent.mkdir(exist_ok=True)
    T, t0 = rule.terrain(), time.time()
    A, ma, ga = O.load(track, da)
    B, mb, gb = O.load(track, db)
    A, B = np.asarray(A), np.asarray(B)
    e = (T[f"vis{track}"] >= .5) & (T["slope"] >= 20) & (abs(T["X"] - rule.SRC[0]) < 8400) & (abs(T["Y"] - rule.SRC[1]) < 7800)
    chk = np.add.outer(np.arange(e.shape[0]), np.arange(e.shape[1])) % 2 == 0
    e &= chk | (T["dist"] < 1200)
    ii, jj = np.where(e)
    X, Y = T["X"][ii, jj], T["Y"][ii, jj]
    P = np.stack(O.to_ecef.transform(X, Y, O.height(X, Y)), -1)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    dj = inject / ga.dr
    res = np.full((len(ii), 4), np.nan, "f4")

    def work(k):
        ia, ja = int(round(la[k])), int(round(sa[k]))
        ib, jb = int(round(lb[k])), int(round(sb[k]))
        ca, cb = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
        if ca is None or cb is None:
            return
        if inject:  # delay in range by a phase ramp across the range spectrum
            f = np.fft.fftfreq(NS)
            cb = np.fft.ifft(np.fft.fft(cb, axis=1) * np.exp(-2j * np.pi * f * dj), axis=1)
        res[k] = O.shift(ca, cb, ((lb[k] - ib) - (la[k] - ia), (sb[k] - jb) - (sa[k] - ja)))

    with ThreadPoolExecutor(2) as ex:
        list(ex.map(work, range(len(ii)), chunksize=64))
    m = {k: np.full(e.shape, np.nan, "f4") for k in ("az", "rg", "peak", "snr")}
    for n, k in enumerate(("az", "rg", "peak", "snr")):
        m[k][ii, jj] = res[:, n]
    m["rg"] *= ga.dr
    m["az"] *= 13.9
    tmp = out.with_suffix(".part.npz")
    np.savez_compressed(tmp, **m)
    tmp.replace(out)
    far = T["dist"] > 5000
    q = far & (m["snr"] >= 5) & np.isfinite(m["rg"]) & (T["rgi"] < .5)
    v = m["rg"][q]
    print(f"{out.stem}: {len(ii)} points, {time.time() - t0:.0f} s; blind rock n={q.sum()} median {np.median(v):+.3f} m, "
          f"robust sd {1.4826 * np.median(np.abs(v - np.median(v))):.3f} m", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
