"""H01d: rescore the two Alaska windows of H01 with look vectors turned onto the map axes. Detector, thresholds and scoring code are the frozen ones; only the terrain call differs.

    runlocal.py alaska_fix.py score BUDGET_S
    runlocal.py alaska_fix.py rates          (runs the registered rates.py on a folder where only the Alaska files are replaced)"""
import glob
import json
import os
import runpy
import sys
import time

import win

F = f"{win.W}/h01d"
os.makedirs(f"{F}/res", exist_ok=True)

if sys.argv[1] == "score":
    import holdout
    import terrain2
    holdout.terrain, holdout.RES = terrain2.terrain, f"{F}/res"
    t0, left = time.time(), 0
    for w in json.load(open(f"{win.W}/windows.json"))["windows"]:
        if w["region"] != "Alaska":
            continue
        prev = None
        for p in w["pairs"]:
            fn = f"{F}/res/{w['id']}_{p['d1']}_{p['d2']}"
            if not os.path.exists(f"{win.W}/res/{w['id']}_{p['d1']}_{p['d2']}.json"):
                continue
            if os.path.exists(fn + ".json"):
                r = json.load(open(fn + ".json"))
                prev = dict(d2=p["d2"], cl=r["phase"]["clusters"], lab=holdout.np.load(fn + ".npz")["phase"].astype("i4"), x=r["x0"] + 80.0 * holdout.np.arange(r["shape"][1]), y=r["y0"] - 80.0 * holdout.np.arange(r["shape"][0]))
                continue
            if time.time() - t0 > float(sys.argv[2]):
                left += 1
                continue
            prev = holdout.one(w, p, prev)
    print("alaska pairs left", left)
else:
    for f in glob.glob(f"{win.W}/res/*"):
        b = os.path.basename(f)
        if not b.startswith("Alaska") and not os.path.exists(f"{F}/res/{b}"):
            os.link(f, f"{F}/res/{b}")
    win.W = F
    runpy.run_path(f"{win.ROOT}/code/nisar/rates.py", run_name="__main__")
