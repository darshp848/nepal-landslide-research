"""Second look at real pictures: a fast landslide, one picture a week (Grabengufer, Zenodo 14260180, CC BY 4.0, folder Wcam04).

    real_weekly.py FOLDER     prints the shift of still rock and of the rubble stream from each week to the next, in pixels
"""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cv2
import numpy as np
from slopecam.match import Spectral
from slopecam.tracker import Files, Layout, Tracker

STEP = 48
# still: the peak in the background (every other column is a check zone); moving: the pale stream of blocks
xy, zone = [], []
for y in range(330, 620, STEP):
    for i, x in enumerate(range(760, 1400, STEP)):
        if y > 300 + abs(x - 960) * 0.75:
            xy.append((x, y)); zone.append(0 if i % 4 == 1 else -1)
for y in range(520, 900, STEP):
    for x in range(60, 420, STEP):
        xy.append((x, y)); zone.append(-1)
for y in range(780, 1250, STEP):
    for x in range(330, 900, STEP):
        if abs((y - 1000) + 0.75 * (x - 600)) < 140:
            xy.append((x, y)); zone.append(1 if x < 600 else 2)
L = Layout(xy, zone, np.full(len(xy), 500.0), 1e-3, (2048, 1536))
S = dict(patch_px=80, search_px=24, min_peak=0.12, min_refs=8, robust_px=0.3)
fs = sorted(glob.glob(os.path.join(sys.argv[1], "*.jpg")))
tr = Tracker(L, S)
print("patches: camera", (L.zone < 0).sum(), "check", (L.zone == 0).sum(), "stream", (L.zone == 1).sum(), (L.zone == 2).sum())
last, out = None, []
for f in fs:
    P, off, ok = tr._patches(Files([f]), np.zeros(2))
    ref = dict(P=np.round(P).astype(np.uint8), off=off, use=ok)
    if last is not None:
        r = tr._pair(tr.sp.spectra(P), P, off, ok, last)
        if r is None:
            print(os.path.basename(f)[1:7], "cannot see")
        else:
            m = np.array([np.nanmedian(r[0][L.zone == z], 0) for z in range(L.nz)])
            n = [int(np.isfinite(r[0][L.zone == z][:, 0]).sum()) for z in range(L.nz)]
            out.append(m); print(os.path.basename(f)[1:7], "check", np.round(m[0], 2), "stream", np.round(m[1], 2), np.round(m[2], 2), "patches", n)
    last = ref
o = np.array(out)
print("weeks", len(o), "| typical (median) check", np.round(np.nanmedian(o[:, 0], 0), 2), "stream", np.round(np.nanmedian(o[:, 1], 0), 2), np.round(np.nanmedian(o[:, 2], 0), 2),
      "| scatter of check, px", np.round(1.48 * np.nanmedian(np.abs(o[:, 0] - np.nanmedian(o[:, 0], 0)), 0), 2))
