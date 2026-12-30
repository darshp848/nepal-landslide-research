"""Sanity check of holdout geometry, no thresholds involved: do glacier clusters in the offsets move downhill? And how do sign and slope facing split?"""
import glob
import json
from collections import Counter

for f in sorted(glob.glob("./data/nisar/holdout/res/*.json")):
    r = json.load(open(f))
    for key in ("offset", "phase"):
        for nm, want in (("glacier", True), ("off glacier", False)):
            c = [q for q in (r.get(key) or {}).get("clusters", []) if q["is_glacier"] == want and abs(q["los_down"]) >= 0.2]
            if len(c) < 3:
                continue
            t = Counter(("+" if q["sign"] > 0 else "-") + (" away-facing" if q["los_down"] > 0 else " toward-facing") for q in c)
            dn = sum(q["sign"] * q["los_down"] > 0 for q in c)
            print(f"{r['window'] + ' ' + r['d1'] + '-' + r['d2']:36s} {r['track']}{r['dirn']} {key:6s} {nm:11s} downhill {dn} of {len(c)} | {dict(t)}")
