"""Save a small crop of one real NISAR GOFF file with the original layout, so that a tool can be tried on it without a login.

    python goff_crop.py 0        # number of the pair, 0 to 4

The crop holds satellite data: it stays on this machine and never goes into the repository."""
import os
import sys
import time

import h5py
import numpy as np
from remote import ROOT, granules, open_h5, read_win

PAIRS = [("20260608", "20260620"), ("20260620", "20260702"), ("20260702", "20260714"), ("20260714", "20260726"), ("20260726", "20260819")]
CX, CY, HALF = 355400.0, 3130040.0, 15000.0
OUT = f"{ROOT}/data/nisar/goff_crops"
SKIP = {"DIMENSION_LIST", "REFERENCE_LIST", "CLASS", "NAME", "_Netcdf4Dimid", "_Netcdf4Coordinates"}


def attrs(a, b):
    for k, v in a.attrs.items():
        if k not in SKIP:
            b.attrs[k] = v


def put(dst, name, src, data):
    d = dst.create_dataset(name, data=data, dtype=src.dtype)
    attrs(src, d)


def main(i):
    os.makedirs(OUT, exist_ok=True)
    d1, d2 = PAIRS[i]
    g = [q for q in granules() if q["type"] == "GOFF" and q["h5"] and q.get("track") == "098" and q["ver"] == "PR"
         and q["dates"][0] == d1 and q["dates"][2] == d2 and q["cridv"] == "X05026"]
    assert len(g) == 1, (d1, d2, len(g))
    fn = f"{OUT}/098_{d1}_{d2}_X05026_crop.h5"
    if os.path.exists(fn):
        print("exists", fn)
        return
    t = time.time()
    h, f = open_h5(g[0]["h5"])
    with h5py.File(fn + ".part", "w") as o:
        for grp in ("science/LSAR/identification", "science/LSAR/GOFF/metadata/processingInformation/parameters"):
            def visit(n, it, grp=grp):
                if isinstance(it, h5py.Dataset) and it.size < 200000:
                    put(o, f"{grp}/{n}", it, it[()])
            h[grp].visititems(visit)
        c = "science/LSAR/GOFF/metadata/radarGrid"
        for n in ("xCoordinates", "yCoordinates", "heightAboveEllipsoid", "losUnitVectorX", "losUnitVectorY", "incidenceAngle", "groundTrackVelocity"):
            if n in h[c]:
                put(o, f"{c}/{n}", h[c][n], h[c][n][()])
        p = "science/LSAR/GOFF/grids/frequencyA/pixelOffsets"
        P = h[p]
        x, y = P["xCoordinates"][:], P["yCoordinates"][:]
        cc = np.where(abs(x - CX) <= HALF)[0]
        rr = np.where(abs(y - CY) <= HALF)[0]
        w = rr[0], rr[-1] + 1, cc[0], cc[-1] + 1
        for q, base in [(P, p)] + [(P[f"HH/{la}"], f"{p}/HH/{la}") for la in ("layer1", "layer2", "layer3")]:
            assert np.array_equal(q["xCoordinates"][:], x) and np.array_equal(q["yCoordinates"][:], y)
            put(o, f"{base}/xCoordinates", q["xCoordinates"], x[w[2]:w[3]])
            put(o, f"{base}/yCoordinates", q["yCoordinates"], y[w[0]:w[1]])
            put(o, f"{base}/projection", q["projection"], q["projection"][()])
        put(o, f"{p}/mask", P["mask"], read_win(P["mask"], f, *w))
        for la in ("layer1", "layer2", "layer3"):
            for n in ("slantRangeOffset", "alongTrackOffset"):
                put(o, f"{p}/HH/{la}/{n}", P[f"HH/{la}/{n}"], read_win(P[f"HH/{la}/{n}"], f, *w))
    os.replace(fn + ".part", fn)
    print(f"{d1}-{d2}: {f.bytes / 1e6:.0f} MB read in {time.time() - t:.0f} s, crop {os.path.getsize(fn) / 1e6:.1f} MB")


main(int(sys.argv[1]))
