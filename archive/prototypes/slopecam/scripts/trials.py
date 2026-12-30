"""Made-up campaigns: a 30-day run of hourly pictures in which nothing moves, and side branches in which a block shifts.

    trials.py --seed 1 --dist 3000 --out work/a.json [--days 30] [--branch 8,12,16,20,24] [--set key=value ...]
"""
import argparse, copy, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cv2
import numpy as np
from slopecam.sim import HOURS, H, PIX_RAD, W, Picture, Scene, Weather
from slopecam.tracker import DEFAULTS, Tracker, grid_layout

cv2.setNumThreads(1)


def layout_for(sc, seed, **kw):
    r = np.random.default_rng([seed, 11])
    e = 1 + r.normal(0, 0.03)                                          # the map gives the distance to about 3 %
    def dist(x, y):
        return (dist0(x, y) - sc.dist) * r.normal(1, 0.1) + sc.dist * e
    def dist0(x, y):
        return cv2.remap(sc.range, (np.asarray(x) / 64).astype(np.float32), (np.asarray(y) / 64).astype(np.float32), cv2.INTER_LINEAR).ravel()
    return grid_layout(dist=dist, pix_rad=PIX_RAD, **kw)


def fork(tr):
    n = copy.copy(tr)
    n.bank, n.pos, n.log = list(tr.bank), list(tr.pos), []
    for k in tr.KEEP:
        setattr(n, k, copy.copy(getattr(tr, k)))
    return n


def slim(r):
    return dict(t=r["t"], clear=round(r["clear"], 3), state=r["state"], n=r["n"], unseen=r["unseen"], notes=r["notes"], zone=r["zone"], moved=r["moved"],
                pos=None if r["pos_cm"] is None else np.round(r["pos_cm"], 2).tolist(), move=np.round(r["move_cm"], 2).tolist(),
                err=np.round(np.nan_to_num(r["err_cm"], nan=-1), 2).tolist())


def run(seed, dist, days=30, branches=(8, 12, 16, 20, 24), sizes=(5.0,), variants=None, hetero=0.10, frames=8, clear=False, quiet=False, slow=0.7):
    """variants: {name: settings}. All see the same pictures."""
    variants = variants or {"main": {}}
    sc = Scene(seed, dist, hetero, slow)
    wx = Weather(seed, days, clear).rows
    lay = layout_for(sc, seed)
    tr = {k: Tracker(lay, v) for k, v in variants.items()}
    truly = [z for z in range(lay.nz) if sc.mask(lay.xy[lay.zone == z][:, 0], lay.xy[lay.zone == z][:, 1]).mean() > 0.5]
    partly = [z for z in range(lay.nz) if sc.mask(lay.xy[lay.zone == z][:, 0], lay.xy[lay.zone == z][:, 1]).max() > 0]
    out = dict(partly=partly, seed=seed, dist=dist, hetero=hetero, slow=slow, cm=lay.cm.tolist(), truly=truly, hours=[], trials=[], logs={k: [] for k in tr})
    rng = np.random.default_rng([seed, 12])
    live = []
    t0 = time.time()
    for w in wx:
        if w["slot"] == 5 and w["day"] in branches:                   # the block jumps between 11 and 12 o'clock
            for cm in sizes:
                a = np.radians(90 + rng.uniform(-60, 60))             # mostly downhill in the picture
                d = np.array([np.cos(a), np.sin(a)]) * cm / (sc.cm)
                live.append(dict(t=w["t"] - 0.5, cm=cm, disp=d, tr={k: fork(v) for k, v in tr.items()}, seen=0, hrs=[]))
        pic = Picture(sc, w, frames=frames)
        hid = pic.hidden()
        out["hours"].append(dict(t=w["t"], hidden=hid, snow=pic.snow_cover, state=w["state"], sunny=w["sunny"]))
        for b in list(live):
            if w["t"] > b["t"] + 24:
                out["trials"].append(dict(t=b["t"], cm=b["cm"], disp_cm=(b["disp"] * sc.cm).tolist(), usable=sum(h <= 0.5 for h in b["hrs"]),
                                          logs={k: [slim(r) for r in v.log] for k, v in b["tr"].items()}))
                live.remove(b)
                continue
            b["hrs"].append(hid)
            q = copy.copy(pic); q.disp = b["disp"]
            for v in b["tr"].values():
                v.step(q, w["t"], w["slot"])
        for k, v in tr.items():
            out["logs"][k].append(slim(v.step(pic, w["t"], w["slot"])))
        if not quiet and w["slot"] == 10 and w["day"] % 5 == 4:
            print(seed, dist, "day", w["day"], round(time.time() - t0), "s", flush=True)
    return out


def summary(o, name):
    H_, L = o["hours"], o["logs"][name]
    P = np.array([l["pos"] if l["pos"] else np.full((len(o["cm"]), 2), np.nan) for l in L], float)
    vis = np.isfinite(P[:, :, 0]).any(1)
    with np.errstate(all="ignore"):
        sc = np.nanstd(P[vis], 0).max(1) if vis.any() else np.array([np.nan])
    big = [l["state"] == "CANNOT_SEE" for h, l in zip(H_, L) if h["hidden"] > 0.5]
    clr = [l["state"] == "CANNOT_SEE" for h, l in zip(H_, L) if h["hidden"] < 0.2 and h["snow"] == 0]
    ep, last = 0, -99
    for l in L:
        if l["state"] == "MOVED":
            ep += l["t"] - last >= 24; last = l["t"]
    tr = []
    for b in o["trials"]:
        lg = b["logs"][name]
        # a zone that the undisturbed run also calls moved at that hour does not count as found
        base = {l["t"]: set(l["moved"]) for l in L}
        hit = next((l["t"] - b["t"] for l in lg if 0 < l["t"] - b["t"] <= 24
                    and l["state"] == "MOVED" and l["zone"] in o["truly"]
                    and l["zone"] not in base.get(l["t"], set())), None)
        tr.append((b["usable"], hit, b["cm"]))
    ok = [x for x in tr if x[0] >= 3 and x[2] == 5]
    near = set(o.get("partly", o["truly"]))
    wrong = sum(bool(set(l["moved"]) - near - base.get(l["t"], set())) for b in o["trials"] for l in b["logs"][name])
    verdict = np.mean([l["state"] in ("STILL", "MOVED") for l in L])
    return dict(verdict=float(verdict), moved_pictures=sum(l["state"] == "MOVED" for l in L), wrong=int(wrong), scatter_med=float(np.nanmedian(sc)), scatter_max=float(np.nanmax(sc)), hidden=len(big), hidden_said=int(sum(big)), clear=len(clr),
                clear_wrong=int(sum(clr)), false=int(ep), trials=len(ok), found=sum(x[1] is not None for x in ok),
                all_trials=sum(x[2] == 5 for x in tr), all_found=sum(x[1] is not None for x in tr if x[2] == 5))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, required=True); a.add_argument("--dist", type=float, default=3000)
    a.add_argument("--days", type=int, default=30); a.add_argument("--branch", default="8,12,16,20,24")
    a.add_argument("--sizes", default="5"); a.add_argument("--hetero", type=float, default=0.10); a.add_argument("--slow", type=float, default=0.7)
    a.add_argument("--frames", type=int, default=8); a.add_argument("--clear", action="store_true")
    a.add_argument("--variants", help="JSON file {name: settings}"); a.add_argument("--out", required=True)
    a = a.parse_args()
    v = json.load(open(a.variants)) if a.variants else None
    o = run(a.seed, a.dist, a.days, [int(x) for x in a.branch.split(",") if x], [float(x) for x in a.sizes.split(",")], v, a.hetero, a.frames, a.clear, slow=a.slow)
    json.dump(o, open(a.out, "w"))
    for k in o["logs"]:
        print(a.seed, a.dist, k, json.dumps(summary(o, k)))
