"""Small windows of GSLC (complex, about 6 x 6 km) and GOFF (three offset layers, 40 x 40 km) for chosen dates.

    runlocal.py fetch_small.py GSLC 098 20251101 20260831 110
    runlocal.py fetch_small.py GOFF 098 20260601 20260819 110
"""
import os
import sys
import time

import numpy as np
from remote import ROOT, granules, open_h5, read_win

typ, trk, d0, d1, budget = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
CX, CY = 355400.0, 3130040.0
HALF = 3000.0 if typ == "GSLC" else 20000.0
OUT = f"{ROOT}/data/nisar/{typ.lower()}"
os.makedirs(OUT, exist_ok=True)


def win(x, y):
    c = np.where((x >= CX - HALF) & (x < CX + HALF))[0]
    r = np.where((y >= CY - HALF) & (y < CY + HALF))[0]
    return r[0], r[-1] + 1, c[0], c[-1] + 1


def gslc(h, f, out):
    B = h["science/LSAR/GSLC/grids/frequencyA"]
    pols = [p.decode() for p in B["listOfPolarizations"][:]]
    x, y = B["xCoordinates"][:], B["yCoordinates"][:]
    w = win(x, y)
    out["x"], out["y"], out["pols"] = x[w[2]:w[3]], y[w[0]:w[1]], np.array(pols)
    out["wavelength"] = 299792458.0 / float(B["centerFrequency"][()])
    for p in pols:
        if p == "HH":
            out[p] = read_win(B[p], f, *w).astype("c8")
    out["mask"] = read_win(B["mask"], f, *w).astype("u1") if "mask" in B else np.zeros(1)


def goff(h, f, out):
    B = h["science/LSAR/GOFF/grids/frequencyA/pixelOffsets"]
    G = B["HH"]
    x, y = G["layer1/xCoordinates"][:], G["layer1/yCoordinates"][:]
    w = win(x, y)
    out["x80"], out["y80"] = x[w[2]:w[3]], y[w[0]:w[1]]
    for la in ("layer1", "layer2", "layer3"):
        for n in ("slantRangeOffset", "alongTrackOffset", "snr", "correlationSurfacePeak", "slantRangeOffsetVariance"):
            out[f"{la}_{n}"] = read_win(G[la][n], f, *w).astype("f4")


best = {}
for g in granules():
    if g["type"] == typ and g["h5"] and g.get("track") == trk and g["ver"] == "PR" and d0 <= g["dates"][0] and g["dates"][-1] <= d1:
        k = (g["dates"][0], g["dates"][2]) if typ == "GOFF" else (g["dates"][0],)
        if k not in best or g["cridv"][1:] > best[k]["cridv"][1:]:
            best[k] = g
t0 = time.time()
for k in sorted(best, reverse=True):
    g = best[k]
    fn = f"{OUT}/{trk}_{'_'.join(k)}_{g['cridv']}.npz"
    if os.path.exists(fn):
        continue
    if time.time() - t0 > budget:
        print("budget used; more files remain", flush=True)
        break
    t = time.time()
    try:
        h, f = open_h5(g["h5"])
        out = {}
        (gslc if typ == "GSLC" else goff)(h, f, out)
        out["proc"] = np.bytes_(h["science/LSAR/identification/processingDateTime"][()])
        h.close()
        with open(fn + ".part", "wb") as fo:
            (np.savez if typ == "GSLC" else np.savez_compressed)(fo, **out)
        os.replace(fn + ".part", fn)
        print(os.path.basename(fn), f"{f.bytes / 1e6:.0f} MB {f.nreq} req {time.time() - t:.0f} s, {os.path.getsize(fn) / 1e6:.0f} MB kept", flush=True)
    except Exception as e:
        print("FAIL", g["name"], type(e).__name__, str(e)[:200], flush=True)
print("done", len(best), "selected")
