"""The hard cases a short 5 cm test does not show, each once in a made-up scene at 3 km:  scenarios.py NAME SEED --out FILE

creep1, creep5: 1 or 5 cm a day from day 5 on.   jump: 75 cm at once on day 9.   gap: 20 cm during 12 blind days (6 to 18).
knock: the camera is turned by 130 px on a random day.   snowstart: snow on the first two days.   still: nothing, in clear air.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from trials import DEFAULTS, Picture, Scene, Tracker, Weather, layout_for, slim

CASES = dict(creep1=(20, lambda d: max(d - 5, 0) * 1.0, {}), creep5=(20, lambda d: max(d - 5, 0) * 5.0, {}), jump=(14, lambda d: 75.0 * (d > 9.4), {}),
             gap=(22, lambda d: 20.0 * (d > 12), dict(blind=(6, 18))), knock=(14, lambda d: 0.0, dict(knock_px=(110, 70))),
             snowstart=(14, lambda d: 0.0, dict(snow_days=(0, 2))))

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("seed", type=int); a.add_argument("--out", required=True)
    a.add_argument("--frames", type=int, default=4); a = a.parse_args()
    days, move, w = CASES[a.name]
    sc = Scene(a.seed, 3000.0); lay = layout_for(sc, a.seed); tr = Tracker(lay); log = []
    truly = [z for z in range(lay.nz) if sc.mask(*lay.xy[lay.zone == z].T).mean() > 0.9]
    for x in Weather(a.seed, days, **w).rows:
        true = move(x["t"] / 24)
        p = Picture(sc, x, disp=(0, true / sc.cm), frames=a.frames)
        r = tr.step(p, x["t"], x["slot"])
        k = [z for z in truly if np.isfinite(r["pos_cm"][z, 1])] if r["pos_cm"] is not None else []
        log.append(dict(slim(r), true=true, hidden=p.hidden(), measured=float(np.median(r["pos_cm"][k, 1])) if k else None, hit=bool(set(r["moved"]) & set(truly))))
    json.dump(dict(case=a.name, seed=a.seed, truly=truly, log=log), open(a.out, "w"))
    print(a.name, a.seed, "zones on the block:", len(truly))
    for d in range(days):
        g = [l for l in log if int(l["t"] // 24) == d]
        m = [l["measured"] for l in g if l["measured"] is not None]
        c = {s: sum(l["state"] == s for l in g) for s in ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")}
        print(f"  day {d:2d} clear {sum(l['hidden'] <= .5 for l in g):2d}/11  true {g[5]['true']:6.1f} cm  measured {np.median(m) if m else float('nan'):6.1f} cm ", " ".join(f"{k} {v}" for k, v in c.items() if v),
              "| right zone" if any(l["hit"] for l in g) else "", "restarted" if any(l["notes"] for l in g) else "")
