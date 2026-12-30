"""Independent interferograms from the cropped bursts: sample both deramped SLCs at the same ground points, flatten with the
orbit/DEM range difference, multilook. No filtering, no unwrapping. Positive phase = away from the satellite (reference x conj(secondary)).
Usage: 11_gslc.py track A:B [A:B ...]    Output ifg/T???_A_B.npz : 40 m complex, amplitude-normalised coherence."""
import json
import sys
import time

import numpy as np
from pyproj import Transformer
from scipy.ndimage import map_coordinates, spline_filter

from s1 import D, Geo, height

to_ecef = Transformer.from_crs(32645, 4978, always_xy=True)
BOX = (349000, 362000, 3124000, 3136000)
DX, DY, LX, LY = 4.0, 10.0, 10, 4  # 40 m x 40 m output


def grid():
    x = np.arange(BOX[0] + DX / 2, BOX[1], DX)
    y = np.arange(BOX[3] - DY / 2, BOX[2], -DY)
    return np.meshgrid(x, y)


def gslc(track, date, X, Y, P):
    p = D / "crops" / f"T{track:03d}_{date}.npy"
    m = json.load(open(p.with_suffix(".json")))
    g = Geo(m)
    q = np.load(p).astype("f4")
    a = q[..., 0] + 1j * q[..., 1]
    del q
    L, S = np.mgrid[m["l0"]:m["l0"] + a.shape[0], m["s0"]:m["s0"] + a.shape[1]]
    a = (a * np.exp(1j * g.ramp(L.astype("f8"), S.astype("f8")))).astype("c8")
    del L, S
    l, s, r = g.rdr(P)
    co = [l - m["l0"], s - m["s0"]]
    out = map_coordinates(spline_filter(a.real, 3, output="f4"), co, order=3, prefilter=False, output="f4") + \
        1j * map_coordinates(spline_filter(a.imag, 3, output="f4"), co, order=3, prefilter=False, output="f4")
    bad = (co[0] < 2) | (co[0] > a.shape[0] - 3) | (co[1] < 2) | (co[1] > a.shape[1] - 3)
    out[bad] = 0
    # put the ramp back at the sampled position, then remove the full geometric range phase
    k = 4 * np.pi / g.lam
    return (out * np.exp(1j * (np.mod(k * r, 2 * np.pi) - g.ramp(l, s)))).astype("c8"), r


def ml(a):
    n, m = a.shape[0] // LY, a.shape[1] // LX
    return a[:n * LY, :m * LX].reshape(n, LY, m, LX).mean((1, 3))


if __name__ == "__main__":
    t0, trk = time.time(), int(sys.argv[1])
    (D / "ifg").mkdir(exist_ok=True)
    X, Y = grid()
    H = height(X.ravel(), Y.ravel()).reshape(X.shape)
    P = np.stack(to_ecef.transform(X, Y, H), -1)
    cache = {}
    for pr in sys.argv[2:]:
        a, b = pr.split(":")
        out = D / "ifg" / f"T{trk:03d}_{a}_{b}.npz"
        if out.exists():
            continue
        for d in (a, b):
            if d not in cache:
                cache[d] = gslc(trk, d, X, Y, P)
        for d in [d for d in cache if d not in (a, b)]:
            del cache[d]
        A, B = cache[a][0], cache[b][0]
        i, pa, pb = ml(A * np.conj(B)), ml(np.abs(A) ** 2), ml(np.abs(B) ** 2)
        c = i / np.sqrt(np.maximum(pa * pb, 1e-6))
        tmp = out.with_suffix(".part.npz")
        np.savez_compressed(tmp, c=c.astype("c8"), pa=pa.astype("f4"), pb=pb.astype("f4"), box=np.array(BOX))
        tmp.replace(out)
        x, y = X[::LY, ::LX][:c.shape[0], :c.shape[1]], Y[::LY, ::LX][:c.shape[0], :c.shape[1]]
        far = np.hypot(x - 355364, y - 3130032) > 5000
        print(pr, f"|coh| 40 looks, source blanked: median {np.median(np.abs(c[far])):.2f}, p90 {np.percentile(np.abs(c[far]), 90):.2f}; {time.time() - t0:.0f} s", flush=True)
