"""Inputs for R01: provisional GSLC (HH, bands A and B), HV of both bands, and band-A RSLC windows in radar geometry."""
import os
import sys
import time

import numpy as np
from remote import ROOT, granules, open_h5, read_win
from scipy.interpolate import RegularGridInterpolator

OUT = f"{ROOT}/data/nisar/r01"
os.makedirs(OUT, exist_ok=True)
budget = float(sys.argv[1])
CX, CY, HALF = 355400.0, 3130040.0, 3000.0
LON, LAT, HGT = 85.5255, 28.2885, 4800.0
gs = [g for g in granules() if g["h5"] and g.get("track") == "098" and g["ver"] == "PR"]


def pick(typ, d, crid):
    return next(g for g in gs if g["type"] == typ and g["dates"][0] == d and g["cridv"] == crid)


def save(fn, **k):
    with open(fn + ".part", "wb") as fo:
        np.savez(fo, **k)
    os.replace(fn + ".part", fn)


def gslc(d, crid, pol):
    h, f = open_h5(pick("GSLC", d, crid)["h5"])
    o = {}
    for b in "AB":
        G = h[f"science/LSAR/GSLC/grids/frequency{b}"]
        x, y = G["xCoordinates"][:], G["yCoordinates"][:]
        c, r = np.where((x >= CX - HALF) & (x < CX + HALF))[0], np.where((y >= CY - HALF) & (y < CY + HALF))[0]
        o[b] = read_win(G[pol], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("c8")
        o["x" + b], o["y" + b], o["f" + b] = x[c], y[r], float(G["centerFrequency"][()])
    h.close()
    return o, f


def rslc(d, crid):
    h, f = open_h5(pick("RSLC", d, crid)["h5"])
    R = h["science/LSAR/RSLC"]
    G = R["metadata/geolocationGrid"]
    hh, t, r = G["heightAboveEllipsoid"][:], G["zeroDopplerTime"][:], G["slantRange"][:]
    k = np.where((hh >= 2500) & (hh <= 7500))[0]
    o = {}
    for n in ("coordinateX", "coordinateY"):
        ds = G[n]
        rng = [(i.byte_offset, i.size) for kk in k for j in (0, 1) for i in [ds.id.get_chunk_info_by_coord((int(kk), j * 512, 0))]]
        f.prefetch(rng)
        o[n] = np.stack([ds[int(kk)] for kk in k])
    m = np.argmin(abs(hh[k] - HGT))
    j = np.unravel_index(np.argmin((o["coordinateX"][m] - LON) ** 2 + (o["coordinateY"][m] - LAT) ** 2), o["coordinateX"][m].shape)
    S = R["swaths"]
    ta, ra = S["zeroDopplerTime"][:], S["frequencyA/slantRange"][:]
    i0, j0 = int(np.argmin(abs(ta - t[j[0]]))), int(np.argmin(abs(ra - r[j[1]])))
    a0, a1, b0, b1 = i0 - 1000, i0 + 1000, j0 - 1200, j0 + 1200
    s = read_win(S["frequencyA/HH"], f, a0, a1, b0, b1).astype("c8")
    q = (slice(None), slice(max(j[0] - 14, 0), j[0] + 15), slice(max(j[1] - 14, 0), j[1] + 15))
    out = dict(HH=s, az=ta[a0:a1], rg=ra[b0:b1], gh=hh[k], gt=t[q[1]], gr=r[q[2]], lon=o["coordinateX"][q], lat=o["coordinateY"][q],
               prf=1 / (ta[1] - ta[0]), units=str(S["zeroDopplerTime"].attrs.get("units", "")))
    h.close()
    return out, f


t0 = time.time()
jobs = [("gslc", d, "P05023", "HH") for d in ("20260819", "20260726", "20260714", "20260702")]
jobs += [("gslc", d, "X05026", "HV") for d in ("20260819", "20260726", "20260714")]
jobs += [("rslc", d, "P05023", "HH") for d in ("20260819", "20260726", "20260714", "20260702")]
for kind, d, crid, pol in jobs:
    fn = f"{OUT}/{kind}_{d}_{crid}_{pol}.npz"
    if os.path.exists(fn):
        continue
    if time.time() - t0 > budget:
        print("budget used", flush=True)
        break
    t = time.time()
    try:
        o, f = gslc(d, crid, pol) if kind == "gslc" else rslc(d, crid)
        save(fn, **o)
        print(os.path.basename(fn), f"{f.bytes / 1e6:.0f} MB {time.time() - t:.0f} s", {k: v.shape for k, v in o.items() if hasattr(v, "ndim") and v.ndim == 2}, flush=True)
    except Exception as e:
        print("FAIL", kind, d, crid, type(e).__name__, str(e)[:200], flush=True)
