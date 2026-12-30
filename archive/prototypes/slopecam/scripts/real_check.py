"""A stricter reading of real_series.py output: false episodes on still rock, and planted shifts counted only where the unshifted
series did not already say MOVED in the same zone, and only if size and direction are right to within half of the shift."""
import json, sys
import numpy as np
o = json.load(open(sys.argv[1]))
for k, lg in o["logs"].items():
    print(k)
    for z in range(4):
        ep, last = [], -99
        for f, l in zip(o["files"], lg):
            if z in l["moved"]:
                if l["t"] - last >= 24:
                    ep.append([f[5:13], f[5:13], 0])
                ep[-1][1] = f[5:13]; ep[-1][2] = max(ep[-1][2], round(float(np.hypot(*l["move"][z])) / 9.3, 2)); last = l["t"]
        print("  still zone", z, "false episodes:", ep)
    base = {l["t"]: set(l["moved"]) for l in lg}
    for px in sorted({b["px"] for b in o["trials"]}):
        n = good = dirty = 0
        for b in o["trials"]:
            if b["px"] != px:
                continue
            L = b["logs"][k]
            for z in range(4):
                if sum(l["pos"] is not None and np.isfinite(l["pos"][z][0]) for l in L) < 3:
                    continue
                if any(z in base.get(l["t"], ()) for l in L):
                    dirty += 1; continue
                n += 1
                good += any(z in l["moved"] and np.hypot(*(np.array(l["move"][z]) / 9.3 - b["mv"][z])) < px / 2 for l in L)
        print(f"  planted {px} px: found with the right size and direction {good} of {n}; left out because the still rock was already called moved: {dirty}")
