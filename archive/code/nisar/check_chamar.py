"""Why is the Chamar source not usable? Visible share by distance, from the stored terrain and stored usable masks of each track."""
import glob
import json
import os

import numpy as np
from pyproj import Transformer
from scipy.signal import fftconvolve

import rule2

H = "./data/nisar/holdout"
done = set()
for f in sorted(glob.glob(f"{H}/res/Event_*.json")):
    r = json.load(open(f))
    if r["window"] in done:
        continue
    done.add(r["window"])
    w = next(q for q in json.load(open(f"{H}/windows.json"))["windows"] if q["id"] == r["window"])
    t = next(q for q in glob.glob(f"{H}/terrain/{r['track']}{r['dirn']}{r['frame']}_{int(r['x0'])}_{int(r['y0'])}_*.npz"))
    T = np.load(t)
    cx, cy = Transformer.from_crs(4326, r["epsg"], always_xy=True).transform(w["lon"], w["lat"])
    X, Y = np.meshgrid(T["x"], T["y"])
    d = np.hypot(X - cx, Y - cy)
    vis = T["lay"] + T["sha"] < 0.5
    cov = fftconvolve(vis.astype("f8"), rule2.RING.astype("f8"), mode="same") / rule2.RING.sum()
    seen = np.unpackbits(np.load(f.replace(".json", ".npz"))["seen"])[:d.size].reshape(d.shape).astype(bool)
    i, j = np.unravel_index(d.argmin(), d.shape)
    print(f"{r['window']} {os.path.basename(t)[:8]} source cell {i},{j} of {d.shape}; DEM {T['h'][i, j]:.0f} m; incidence {T['inc'][i, j]:.1f}; ring cover from geometry alone at the source {cov[i, j]:.2f}")
    for R in (500, 1000, 2000, 4000):
        q = d <= R
        print(f"   within {R} m: visible {vis[q].mean():.2f} (layover {T['lay'][q].mean():.2f}, shadow {T['sha'][q].mean():.2f}), ring cover >= 0.25 in {(cov[q] >= .25).mean():.2f}, usable steep off-glacier in first pair {seen[q].mean():.2f}, slope {np.median(T['slope'][q]):.0f}")
