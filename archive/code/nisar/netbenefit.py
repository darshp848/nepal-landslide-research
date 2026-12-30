"""Unregistered extra asked for by the coordinator: net benefit of acting on each kind of alert (Vickers 2008 decision curves).

Net benefit per alert-unit = hits - false x w, with w = cost of a wasted watch / benefit of a watched failure. Break-even is hits / false.
Units are episodes (alerts that touch across pairs count once). Known scene and event windows are shown apart from the drawn windows."""
import csv
import glob
import json

import numpy as np
from scipy import ndimage as ndi

W = "./data/nisar/holdout/h01d"  # six regions, Alaska rescored; without Alaska: no_alaska
R = [json.load(open(f)) for f in sorted(glob.glob(f"{W}/res/*.json"))]
rel = {}
for q in csv.DictReader(open(f"{W}/holdout_clusters.csv")):
    if q["detector"] == "phase" and q["reliability"]:
        rel[q["window"], q["d1"], q["d2"], q["lon"], q["lat"]] = float(q["reliability"])
KIND = {"all alerts": lambda r, c: True, "no unwrap-risk label": lambda r, c: not c["unwrap_risk"], "persistent": lambda r, c: bool(c.get("persist")),
        "downhill sign": lambda r, c: c["sign"] * c["los_down"] > 0, "reliability >= 0.8": lambda r, c: rel.get((r["window"], r["d1"], r["d2"], str(c["lon"]), str(c["lat"])), 0) >= 0.8}


def episodes(rs, f):
    if not rs:
        return 0
    tot = np.zeros(rs[0]["shape"], bool)
    for r in rs:
        ids = [c["id"] for c in r["phase"]["clusters"] if not c["is_glacier"] and f(r, c)]
        if ids and r["shape"] == rs[0]["shape"] and r["x0"] == rs[0]["x0"]:
            tot |= ndi.binary_dilation(np.isin(np.load(f"{W}/res/{r['window']}_{r['d1']}_{r['d2']}.npz")["phase"], ids), np.ones((3, 3)))
    return int(ndi.label(tot, np.ones((3, 3)))[1])


main = [r for r in R if r["kind"] in ("ice", "dry")]
km = sum(r["phase"]["observable_km2"] * r["dt"] / 30.44 for r in main) / 1000
out = {}
print(f"drawn windows only, {km:.1f} thousand observable km2-months; documented failures inside: 0")
for n, f in KIND.items():
    e = sum(episodes([r for r in main if r["window"] == w], f) for w in sorted({r["window"] for r in main}))
    a = sum(not c["is_glacier"] and f(r, c) for r in main for c in r["phase"]["clusters"])
    out[n] = dict(alerts=a, episodes=e, per_1000=e / km)
    print(f"  {n:22s} alerts {a:5d}, places {e:5d}, {e / km:6.1f} places per 1,000 km2-months; net benefit of acting = -{e / km:.1f} x w per 1,000 km2-months (acting on nothing = 0)")
print("Upper limit on hits: with 0 seen, at most 3.0 (one-sided 95 %), so acting on all alerts could only pay if a watched failure is worth more than "
      f"{out['all alerts']['episodes'] / 3:.0f} wasted watches")
json.dump(out, open(f"{W}/netbenefit.json", "w"), indent=1)
