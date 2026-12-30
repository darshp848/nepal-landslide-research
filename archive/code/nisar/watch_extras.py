"""R05 details, unregistered or corrections: outlines behind the agreement test, Wanlixi's two-band values, sign flips, scatter check on the drawn windows."""
import glob
import json
from collections import defaultdict

import numpy as np

import watch
import watch_run as wr

O = wr.O
load = lambda d: {(j["window"], j["d1"], j["d2"]): j for j in (json.load(open(f)) for f in sorted(glob.glob(f"{O}/{d}/*.json")))}  # noqa: E731
G, B = load("goff"), load("two")
both, allq = set(), set()
for k, b in B.items():
    if b["kind"] != "event":
        for i, q in b["rows"].items():
            allq.add((k[0], i))
            if q["v"] is not None and "down" in (G[k]["rows"] or [{}] * 999)[int(i)]:
                both.add((k[0], i))
print(f"agreement test: {len(allq)} outlines in the quarters, {len(both)} measured by both at least once; zero seen means below {300 / len(both):.2f} % (3 / outlines)")
w = wr.windows(["Event_Wanlixi"])[0]
x, y, epsg, T, S = wr.ground(w)
o = S["source"]
m = watch.template(o["aspect"])[0]
s = (slice(o["r"] - watch.H, o["r"] + watch.H + 1), slice(o["c"] - watch.H, o["c"] + watch.H + 1))
c = float(np.median(watch.downhill(T)[s][m & (T["lay"][s] + T["sha"][s] < 0.5)]))
print("Wanlixi outline", {k: round(v, 2) for k, v in o.items()}, "downslope factor", round(c, 2))
for k, b in B.items():
    if k[0].startswith("Event_Wanlixi"):
        q = b["source"]
        n = np.array([r["v"] for r in b["rows"].values() if r["v"] is not None])
        print("  ", k[1], k[2], "two-band downslope", None if q["v"] is None else round(np.sign(c) * q["v"], 1), "coherence", round(q.get("coh", 0), 2), q["why"], "| neighbours", len(n), "largest", round(float(np.abs(n).max()), 0) if len(n) else None)
f = defaultdict(list)
for k, g in sorted(G.items()):
    if g["kind"] != "event" and g["rows"]:
        for i, q in enumerate(g["rows"]):
            if "down" in q and abs(q["down"]) >= 40:
                f[k[0], i].append((k[1], q["down"]))
fl = [np.sign(b[1]) != np.sign(a[1]) for v in f.values() for a, b in zip(v[:-1], v[1:])]
print(f"slopes with any 40 cm reading: {len(f)}; next large reading on the same slope has the opposite sign in {sum(fl)} of {len(fl)}")
A = [q for g in G.values() if g["kind"] != "event" for q in g["rows"] or [] if "down" in q]
k = [q for q in A if q["mad"] <= 30]
print(f"scatter check on the drawn windows: kept {len(k)} of {len(A)}, 40 cm down {sum(q['down'] >= 40 for q in k)}, up {sum(q['down'] <= -40 for q in k)}; 20 cm down {sum(q['down'] >= 20 for q in k)}, up {sum(q['down'] <= -20 for q in k)}")
l = np.array([q["down"] for q in [G[z]["source"] for z in G if z[0].startswith("Event_Langtang")] if "down" in q])
print(f"scar: {len(l)} pairs, 20 cm or more down in {(l >= 20).sum()}, up in {(l <= -20).sum()}, 40 cm in {(l >= 40).sum()}")
