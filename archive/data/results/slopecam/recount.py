"""Recount the camera judging from the raw runs, without the project's score.py. Usage: cam_recount.py FOLDER"""
import glob
import json
import os
import sys

tot = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], "**", "j2_*.json"), recursive=True)):
    d = json.load(open(f))
    L, H, truly = d["logs"]["main"], d["hours"], set(d["truly"])
    km = int(d["dist"] / 1000)
    base = {l["t"]: set(l["moved"]) for l in L}
    assert len(L) == len(H) and all(l["t"] == h["t"] for l, h in zip(L, H)), f
    found = counts = alltr = foundall = 0
    miss = []
    for tr in d["trials"]:
        hits = []
        for l in tr["logs"]["main"]:
            dt = l["t"] - tr["t"]
            if 0 < dt <= 24 and l["state"] == "MOVED" and l["zone"] in truly and l["zone"] not in base.get(l["t"], set()):
                hits.append(dt)
        use = sum(1 for h in H if 0 < h["t"] - tr["t"] <= 24 and h["hidden"] <= 0.5)
        alltr += 1
        foundall += bool(hits)
        if use >= 3:
            counts += 1
            found += bool(hits)
        if not hits:
            miss.append((round(tr["t"] / 24, 1), "usable", use, tr["usable"]))
    ep, last, days = 0, -1e9, []
    for l in L:
        if l["state"] == "MOVED":
            if l["t"] - last >= 24:
                ep += 1
                days.append((int(l["t"] // 24), l["zone"]))
            last = l["t"]
    hid = [l["state"] == "CANNOT_SEE" for h, l in zip(H, L) if h["hidden"] > 0.5]
    clr = [l["state"] == "CANNOT_SEE" for h, l in zip(H, L) if h["hidden"] < 0.2 and h["snow"] == 0]
    clrL = [l["state"] in ("CANNOT_SEE", "LEARNING") for h, l in zip(H, L) if h["hidden"] < 0.2 and h["snow"] == 0]
    print(os.path.basename(f), d["seed"], km, "km | found %d of %d that count, %d of %d all" % (found, counts, foundall, alltr), "| false", ep, days,
          "| hidden blind %d of %d" % (sum(hid), len(hid)), "| clear blind %d (%d with learning) of %d" % (sum(clr), sum(clrL), len(clr)), "| missed", miss)
    t = tot.setdefault(km, [0] * 8)
    for i, v in enumerate((found, counts, foundall, alltr, sum(hid), len(hid), sum(clr), len(clr))):
        t[i] += v
for km, t in sorted(tot.items()):
    print(km, "km: found %d of %d, all %d of %d, hidden %d of %d, clear blind %d of %d" % tuple(t))
