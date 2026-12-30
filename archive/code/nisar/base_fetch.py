"""R07: perpendicular baseline of every pair with an offset product, one metadata chunk per file.   runlocal.py base_fetch.py BUDGET_S"""
import json
import os
import sys
import time
from collections import defaultdict

import numpy as np
from pyproj import Transformer

import watch_run as wr
from win import open_h5, save_json

FN = f"{wr.O}/baselines.json"
out = json.load(open(FN)) if os.path.exists(FN) else dict(mb=84.4, pairs={})  # 84.4 MB: the probe
by = defaultdict(list)
for w in wr.windows([]):
    for p in w["pairs"]:
        if p.get("goff") and f"{w['id']}_{p['d1']}_{p['d2']}" not in out["pairs"]:
            by[p["goff"]].append((w, p))
t0, left = time.time(), 0
for u, l in by.items():
    if time.time() - t0 > float(sys.argv[1]):
        left += 1
        continue
    h, f = open_h5(u, block=64 << 10)
    R = h["science/LSAR/GOFF/metadata/radarGrid"]
    x, y, z, e = R["xCoordinates"][:], R["yCoordinates"][:], R["heightAboveEllipsoid"][:], int(R["projection"][()])
    k = int(np.argmin(abs(z - 3000)))
    A = R["perpendicularBaseline"]
    got = {}
    for w, p in l:
        cx, cy = Transformer.from_crs(4326, e, always_xy=True).transform(w["lon"], w["lat"])
        r, c = int(np.argmin(abs(y - cy))), int(np.argmin(abs(x - cx)))
        i, j = r // 512, c // 512
        if (i, j) not in got:
            got[i, j] = A[k, 512 * i:512 * (i + 1), 512 * j:512 * (j + 1)]
        a = got[i, j]
        ok = np.isfinite(a) & (np.abs(a) < 5000)
        if not ok.any():
            raise ValueError(f"no baseline in the chunk: {w['id']} {p['d1']}")
        rr, cc = np.where(ok)
        n = int(np.argmin((rr - r % 512) ** 2 + (cc - c % 512) ** 2))  # R07b: nearest valid post, the point can lie just off the radar grid
        v = float(a[rr[n], cc[n]])
        if np.hypot(rr[n] - r % 512, cc[n] - c % 512) > 80:
            print("nearest valid post is", round(float(np.hypot(rr[n] - r % 512, cc[n] - c % 512)) * abs(float(x[1] - x[0])) / 1000), "km away:", w["id"], p["d1"], flush=True)
        out["pairs"][f"{w['id']}_{p['d1']}_{p['d2']}"] = v
    out["mb"] += f.bytes / 1e6
    h.close()
    save_json(FN, out)
print(f"baseline files left {left}; pairs {len(out['pairs'])}, {out['mb']:.0f} MB")
