"""GSLC frequency B (5 MHz at 1293.5 MHz) HH window for chosen dates.  runlocal.py fetch_b.py 110 20260819 20260726 ..."""
import os
import sys
import time

import numpy as np
from remote import ROOT, granules, open_h5, read_win

OUT = f"{ROOT}/data/nisar/gslcb"
os.makedirs(OUT, exist_ok=True)
budget, dates = float(sys.argv[1]), sys.argv[2:]
CX, CY, HALF = 355400.0, 3130040.0, 3000.0
best = {}
for g in granules():
    if g["type"] == "GSLC" and g["h5"] and g.get("track") == "098" and g["ver"] == "PR" and g["dates"][0] in dates:
        if g["dates"][0] not in best or g["cridv"][1:] > best[g["dates"][0]]["cridv"][1:]:
            best[g["dates"][0]] = g
t0 = time.time()
for d in dates:
    fn = f"{OUT}/098_{d}.npz"
    if os.path.exists(fn) or d not in best:
        continue
    if time.time() - t0 > budget:
        print("budget used", flush=True)
        break
    t = time.time()
    h, f = open_h5(best[d]["h5"])
    G = h["science/LSAR/GSLC/grids"]
    B = G["frequencyB"]
    x, y = B["xCoordinates"][:], B["yCoordinates"][:]
    c = np.where(abs(x - CX) < HALF)[0]
    r = np.where(abs(y - CY) < HALF)[0]
    s = read_win(B["HH"], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("c8")
    with open(fn + ".part", "wb") as fo:
        np.savez(fo, HH=s, x=x[c], y=y[r], fA=float(G["frequencyA/centerFrequency"][()]), fB=float(B["centerFrequency"][()]),
                 crid=best[d]["cridv"])
    os.replace(fn + ".part", fn)
    print(d, best[d]["cridv"], s.shape, "spacing", x[1] - x[0], y[1] - y[0], float(B["centerFrequency"][()]) / 1e6, "MHz",
          f"{f.bytes / 1e6:.0f} MB {time.time() - t:.0f} s", "finite", np.isfinite(s).mean().round(3), flush=True)
    h.close()
