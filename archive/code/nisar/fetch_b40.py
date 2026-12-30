"""GSLC frequency B over the full 40 km window for the July-August dates (for the two-band scan). runlocal.py fetch_b40.py 100 dates..."""
import os
import sys
import time

import numpy as np
from remote import ROOT, granules, open_h5, read_win

OUT = f"{ROOT}/data/nisar/gslcb40"
os.makedirs(OUT, exist_ok=True)
budget, dates = float(sys.argv[1]), sys.argv[2:]
CX, CY, HALF = 355400.0, 3130040.0, 20000.0
t0 = time.time()
gs = granules()
for d in dates:
    fn = f"{OUT}/098_{d}.npz"
    if os.path.exists(fn):
        continue
    if time.time() - t0 > budget:
        print("budget used", flush=True)
        break
    g = max((g for g in gs if g["type"] == "GSLC" and g["h5"] and g.get("track") == "098" and g["ver"] == "PR" and g["dates"][0] == d),
            key=lambda g: g["cridv"][1:])
    t = time.time()
    h, f = open_h5(g["h5"])
    G = h["science/LSAR/GSLC/grids"]
    B = G["frequencyB"]
    x, y = B["xCoordinates"][:], B["yCoordinates"][:]
    c, r = np.where(abs(x - CX) < HALF)[0], np.where(abs(y - CY) < HALF)[0]
    s = read_win(B["HH"], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("c8")
    with open(fn + ".part", "wb") as fo:
        np.savez(fo, HH=s, x=x[c], y=y[r], fA=float(G["frequencyA/centerFrequency"][()]), fB=float(B["centerFrequency"][()]))
    os.replace(fn + ".part", fn)
    print(d, g["cridv"], s.shape, f"{f.bytes / 1e6:.0f} MB {time.time() - t:.0f} s", flush=True)
    h.close()
