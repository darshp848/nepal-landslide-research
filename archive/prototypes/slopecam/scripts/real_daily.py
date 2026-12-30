"""Real pictures of other years: Suldenferner, one picture a day, 15 June to 15 October 2016 and, after the camera had been turned,
13 July to 15 October 2017 and 20 May to 28 July 2018 (Zenodo 2424684, CC BY 4.0). With one picture a day the program looks back 4 days instead of 24 hours; nothing else changes.

    real_daily.py FOLDER [--view 2017] --out work/daily.json
"""
import argparse, glob, json, os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
import real_series
from real_series import layout, shifted
from slopecam.tracker import Files, Tracker
from trials import fork, slim

DAILY = dict(window_h=96, base_gap_h=96, base_pictures=12, learn_days=8, ref_smooth_h=30, last_pictures=4, dark_h=240)

# outlines for the turned camera, drawn on the picture of 13 July 2017 before any tracking of that year
VIEW17 = dict(ROCK=[[(230, 60), (300, 90), (350, 140), (410, 220), (420, 270), (330, 280), (290, 300), (180, 290), (190, 180), (240, 120)],
                    [(290, 40), (390, 20), (470, 60), (530, 100), (550, 170), (500, 140), (470, 190), (430, 180), (420, 110), (330, 80)],
                    [(640, 110), (700, 100), (690, 180), (640, 190)], [(880, 100), (930, 80), (980, 130), (1040, 170), (1050, 240), (960, 260), (900, 230), (940, 170)],
                    [(100, 30), (200, 20), (230, 60), (180, 100), (120, 80)]],
              STILL=[(250, 110, 310, 170), (220, 200, 300, 270), (430, 70, 500, 130), (970, 160, 1040, 230)],
              RUBBLE=[(20, 400, 110, 460), (200, 350, 300, 430), (320, 400, 420, 480), (480, 400, 640, 540), (600, 270, 700, 320), (950, 400, 1050, 500)])

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("folder"); a.add_argument("--out", required=True); a.add_argument("--view", default="2015")
    a = a.parse_args()
    if a.view == "2017":
        vars(real_series).update(VIEW17)
    cv2.setNumThreads(1)
    L = layout(); tr = Tracker(L, DAILY)
    fs = sorted(glob.glob(os.path.join(a.folder, "*.jpg")))
    if not fs:
        raise SystemExit("No matching .jpg pictures in " + a.folder)
    t0 = datetime.strptime(os.path.basename(fs[0])[:15], "%Y-%m-%dT%H%M")
    rng, live, out = np.random.default_rng(6), [], dict(cm=L.cm.tolist(), logs={"main": []}, trials=[], files=[os.path.basename(f) for f in fs])
    for i, f in enumerate(fs):
        t = (datetime.strptime(os.path.basename(f)[:15], "%Y-%m-%dT%H%M") - t0).total_seconds() / 3600
        hr = int(os.path.basename(f)[11:13])
        im = cv2.imread(f, 0)
        if i >= 15 and i % 8 == 7:                          # planted shifts, followed for 4 days
            for px in (0.54, 0.81):
                th = rng.uniform(0, 2 * np.pi, 4)
                live.append(dict(t=t - 1, px=px, mv=np.c_[np.cos(th), np.sin(th)] * px, tr=fork(tr)))
        for b in list(live):
            if t > b["t"] + 97:
                out["trials"].append(dict(t=b["t"], px=b["px"], mv=b["mv"].tolist(), logs={"main": [slim(r) for r in b["tr"].log]})); live.remove(b); continue
            b["tr"].step(Files([shifted(im, b["mv"])]), t, hr)
        out["logs"]["main"].append(slim(tr.step(Files([im]), t, hr)))
    json.dump(out, open(a.out, "w"))
    P = np.array([l["pos"] if l["pos"] else np.full((L.nz, 2), np.nan) for l in out["logs"]["main"]], float) / 9.3
    print("pictures", len(fs), "usable", int(np.isfinite(P[:, :, 0]).any(1).sum()))
    print("pictures in which each zone was measured", np.isfinite(P[:, :, 0]).sum(0).tolist())
    print("scatter px, still zones", np.round(np.nanstd(P[:, :4], 0), 3).tolist())
    ok = np.flatnonzero(np.isfinite(P[:, :, 0]).any(1)); n = len(ok) // 5
    print("end minus start px", np.round(np.nanmedian(P[ok][-n:], 0) - np.nanmedian(P[ok][:n], 0), 2).tolist())
    print("pictures in which a zone was called MOVED, still:", [sum(z in l["moved"] for l in out["logs"]["main"]) for z in range(4)], "rubble:", [sum(z in l["moved"] for l in out["logs"]["main"]) for z in range(4, L.nz)])
    base = {l["t"]: set(l["moved"]) for l in out["logs"]["main"]}
    for px in (0.54, 0.81):
        n = good = blind = 0
        for b in [b for b in out["trials"] if b["px"] == px]:
            lg = b["logs"]["main"]
            for z in range(4):
                if sum(l["pos"] is not None and np.isfinite(l["pos"][z][0]) for l in lg) < 3:
                    blind += 1; continue
                n += 1
                good += any(z in l["moved"] and z not in base.get(l["t"], ()) and np.hypot(*(np.array(l["move"][z]) / 9.3 - b["mv"][z])) < px / 2 for l in lg)
        print(f"planted {px} px: found with the right size and direction {good} of {n} where the zone was measured on 3 of the 4 days; not measured {blind}")
