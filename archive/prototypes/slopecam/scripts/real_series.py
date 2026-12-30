"""Real pictures: Suldenferner, hourly, 21 August to 13 September 2015 (Zenodo 1039841, CC BY 4.0).

    real_series.py FOLDER --part tune|judge --out work/real.json [--variants FILE]

The files are named by their time, 2015-08-21T0613.jpg. One picture a time, no bursts. Pixels are treated as if they were
9.3 cm (our lens at 3 km), so 0.54 px = 5 cm. The real camera is wider: 20 mm lens, 215 microradians a pixel.
"""
import argparse, copy, glob, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cv2
import numpy as np
from slopecam.tracker import Files, Layout, Tracker
from trials import fork, slim

K = 5184 / 1100
# outlines drawn by hand on one clear picture, before any tracking, in a view 1100 px wide
ROCK = [[(10, 90), (60, 100), (60, 290), (10, 310)], [(250, 30), (330, 40), (400, 110), (430, 200), (420, 290), (340, 300), (300, 280), (310, 190), (250, 100)],
        [(110, 150), (170, 170), (180, 270), (110, 280)], [(470, 60), (600, 100), (660, 160), (660, 230), (590, 190), (540, 130)],
        [(700, 120), (790, 110), (780, 190), (720, 200)], [(960, 130), (1060, 150), (1080, 240), (1000, 270), (900, 240)]]
STILL = [(330, 90, 400, 160), (340, 200, 420, 270), (560, 100, 640, 180), (960, 160, 1040, 230)]
RUBBLE = [(100, 420, 200, 500), (200, 350, 300, 430), (320, 400, 420, 480), (480, 400, 640, 540), (600, 270, 700, 320), (950, 400, 1050, 500)]


def layout():
    g = np.stack(np.meshgrid(np.arange(8, 1100, 14), np.arange(20, 725, 14)), -1).reshape(-1, 2).astype(np.float32)
    xy, zone = [], []
    for p in g:
        q = (float(p[0]), float(p[1]))
        z = None
        if any(cv2.pointPolygonTest(np.float32(r), q, False) >= 0 for r in ROCK):
            z = -1
            for i, b in enumerate(STILL):
                if b[0] - 12 <= q[0] <= b[2] + 12 and b[1] - 12 <= q[1] <= b[3] + 12:
                    z = i if b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3] else None
        for i, b in enumerate(RUBBLE):
            if b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3]:
                z = len(STILL) + i
        if z is not None:
            xy.append(np.array(q) * K); zone.append(z)
    return Layout(xy, zone, np.full(len(xy), 3000.0), 3.1e-5, (5184, 3456))


def shifted(im, moves):
    """A copy in which the still-rock boxes are moved by known sub-pixel shifts."""
    im = im.copy()
    for b, d in zip(STILL, moves):
        x0, y0, x1, y1 = [int(v * K) for v in (b[0] - 11, b[1] - 11, b[2] + 11, b[3] + 11)]
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        im[y0:y1, x0:x1] = cv2.remap(im, xx - np.float32(d[0]), yy - np.float32(d[1]), cv2.INTER_LANCZOS4)
    return im


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder"); a.add_argument("--part", default="tune"); a.add_argument("--out", required=True); a.add_argument("--variants")
    a.add_argument("--sizes", default="0.54,0.81"); a.add_argument("--every", type=int, default=2)
    a = a.parse_args()
    cv2.setNumThreads(1)
    var = json.load(open(a.variants)) if a.variants else {"main": {}}
    L = layout()
    print("patches", len(L.xy), "still rock used for the camera", int((L.zone < 0).sum()), "in zones", [int((L.zone == z).sum()) for z in range(L.nz)])
    fs = sorted(glob.glob(os.path.join(a.folder, "*.jpg")))
    day = lambda f: (int(os.path.basename(f)[5:7]) - 8) * 31 + int(os.path.basename(f)[8:10]) - 21
    fs = [f for f in fs if a.part == "all" or (day(f) < 8) == (a.part == "tune")]
    tr = {k: Tracker(L, v) for k, v in var.items()}
    rng, live, out = np.random.default_rng(5), [], dict(cm=L.cm.tolist(), logs={k: [] for k in tr}, trials=[], files=[os.path.basename(f) for f in fs])
    if not fs:
        raise SystemExit("No matching .jpg pictures in " + a.folder)
    first = day(fs[0])
    for f in fs:
        h = int(os.path.basename(f)[11:13]); d = day(f) - first; t = 24.0 * d + h
        im = cv2.imread(f, 0)
        if h == 12 and d >= 5 and (d - 5) % a.every == 0:
            for px in [float(x) for x in a.sizes.split(",")]:
                th = rng.uniform(0, 2 * np.pi, len(STILL))
                live.append(dict(t=t - .5, px=px, mv=np.c_[np.cos(th), np.sin(th)] * px, tr={k: fork(v) for k, v in tr.items()}))
        for b in list(live):
            if t > b["t"] + 24:
                out["trials"].append(dict(t=b["t"], px=b["px"], mv=b["mv"].tolist(), logs={k: [slim(r) for r in v.log] for k, v in b["tr"].items()}))
                live.remove(b); continue
            p = Files([shifted(im, b["mv"])])
            for v in b["tr"].values():
                v.step(p, t, h - 6)
        p = Files([im])
        for k, v in tr.items():
            out["logs"][k].append(slim(v.step(p, t, h - 6)))
    json.dump(out, open(a.out, "w"))
    for k in tr:
        lg = out["logs"][k]
        P = np.array([l["pos"] if l["pos"] else np.full((L.nz, 2), np.nan) for l in lg], float)
        ok = np.isfinite(P[:, 0, 0])
        with np.errstate(all="ignore"):
            print(k, "usable", int(ok.sum()), "of", len(lg), "| scatter px, still:", np.round(np.nanstd(P[:, :4], 0) / 9.3, 3).tolist())
            n = max(int(ok.sum()) // 5, 1)
            print("   end minus start px:", np.round((np.nanmedian(P[ok][-n:], 0) - np.nanmedian(P[ok][:n], 0)) / 9.3, 2).tolist())
        print("   false MOVED on still rock, pictures:", sum(any(z < 4 for z in l["moved"]) for l in lg), " MOVED on rubble:", [sum(z in l["moved"] for l in lg) for z in range(4, L.nz)])
        for px in sorted({b["px"] for b in out["trials"]}):
            c = [(z in {m for l in b["logs"][k] for m in l["moved"]}) for b in out["trials"] if b["px"] == px for z in range(4) if sum(l["pos"] is not None and np.isfinite(l["pos"][z][0]) for l in b["logs"][k]) >= 3]
            print("   planted", px, "px found", sum(c), "of", len(c), "(blind trials left out:", 4 * sum(b["px"] == px for b in out["trials"]) - len(c), ")")
