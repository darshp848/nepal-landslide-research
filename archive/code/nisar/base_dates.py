"""Post hoc, after R07: if not the baseline, do the sign flips come from one bad image? Two pairs in a row share an image; an error in it gives opposite signs.
Compares neighbours that share an image with pairs further apart. Saved readings only."""
import glob
import json
from collections import defaultdict

import numpy as np

import watch_run as wr

G = defaultdict(list)
for f in sorted(glob.glob(f"{wr.O}/goff/*.json")):
    g = json.load(open(f))
    if g["kind"] != "event" and g["rows"]:
        G[g["window"]].append((g["d1"], g["d2"], [q.get("down", np.nan) for q in g["rows"]]))
sh, no, cs, cn = [], [], [], []
for w, l in G.items():
    l.sort(key=lambda q: q[0])
    V = np.array([q[2] for q in l], float)
    for i in range(len(l)):
        for j in range(i + 1, len(l)):
            a, b = V[i], V[j]
            k = np.isfinite(a) & np.isfinite(b)
            share = l[i][1] == l[j][0]
            for p, q in ((a, b), (b, a)):
                m = k & (np.abs(p) >= 40)
                (sh if share else no).extend((q[m] / p[m]).tolist())
            m = k & (np.abs(a) < 40) & (np.abs(b) < 40)
            (cs if share else cn).append((float((a[m] * b[m]).sum()), float((a[m] ** 2).sum()), float((b[m] ** 2).sum())))
for nm, q in (("the pair next to it, sharing an image", sh), ("pairs sharing no image", no)):
    q = np.array(q)
    print(f"large reading against {nm}: n {len(q)}, opposite sign {100 * (q < 0).mean():.0f} %, opposite and at least half as large {100 * (q <= -0.5).mean():.0f} %, same sign and at least half {100 * (q >= 0.5).mean():.0f} %")
for nm, q in (("sharing an image", cs), ("sharing none", cn)):
    q = np.array(q).sum(0)
    print(f"small readings, correlation of pairs {nm}: {q[0] / np.sqrt(q[1] * q[2]):+.2f} (-0.5 if all error belonged to single images, 0 if to pairs)")
