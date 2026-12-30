"""One row per case: why it can or cannot be used, and the results of both rules. Writes coh/case_table.csv. Uses only numbers already decided by 50, 53 and rule_b."""
import csv
import glob
import json
import os

import numpy as np

import coh_lib as L

C = L.Q
rd = lambda f: json.load(open(C / f))  # noqa: E731
cases, plan, use, name = rd("cases.json"), rd("plan.json"), rd("usable.json"), rd("names.json")
A = list(csv.DictReader(open(C / "results_a.csv"))) if (C / "results_a.csv").exists() else []
B = list(csv.DictReader(open(C / "results_b.csv"))) if (C / "results_b.csv").exists() else []
rows = []
for k, c in cases.items():
    u = use.get(k, {})
    o = dict(case=name.get(k, k), id=k, tier=c["tier"], failure=c["failure_utc"], tracks=len(plan[k]), with_images=sum("why" not in r for r in plan[k]))
    seen = []
    for t, v in u.items():
        d = C / k / f"T{int(t):03d}"
        if not v.get("sees") or not (d / "geom.npz").exists():
            continue
        g = np.load(d / "geom.npz")
        rock = g["scar"] & g["vis"].astype(bool) & ~g["ice"].astype(bool)
        y1 = c["failure_utc"][:4]
        w0 = [x["pairs"][p] for x in plan[k] if str(x["track"]) == t and "why" not in x for p in x["pairs"] if p.endswith("_w0") and p[:4] != y1]
        z = []
        for a in w0:
            f = d / f"{a[0].split('_')[3][:8]}_{a[1].split('_')[3][:8]}.npz"
            if f.exists() and rock.sum() >= 100:
                q = np.load(f)["c"][rock] / 250.0
                z.append(q[q > 0].mean() if (q > 0).any() else np.nan)
        seen.append((v.get("usual"), t, v["dir"], v["days_before"], v["visible"], v.get("matched"), v.get("usable"), v.get("why"), int(rock.sum()), round(float(np.median(z)), 3) if z else None))
    o["seen_tracks"] = len(seen)
    if seen:
        s = max(seen, key=lambda q: (bool(q[6]), q[0] if q[0] == q[0] and q[0] is not None else 0))
        p = next((t for t, v in u.items() if v.get("primary")), None)
        s = next((q for q in seen if q[1] == p), s)
        o.update(best_track=s[1], dir=s[2], days_before=s[3], visible=s[4], usual=s[0], similar=s[5], usable_a=bool(s[6]), why=s[7], icefree_px=s[8], usual_icefree=s[9])
    else:
        o.update(usable_a=False, why="; ".join(sorted({r["why"] for r in plan[k] if "why" in r} | {v["why"] for v in u.values() if "why" in v})))
    for nm, R in (("A", A), ("B", B)):
        r = next((x for x in R if x["case"] == k and x["primary"] == "True" and x["week"] == "0"), None)
        if r:
            o.update({f"{nm}_{q}": r.get(q) for q in ("now", "drop", "p", "hit", "p_if_moved_100m", "usual", "similar_drop30", "usable", "why") if q in r})
    rows.append(o)
ks = list(dict.fromkeys(q for r in rows for q in r))
with open(C / "case_table.csv", "w", newline="") as h:
    w = csv.DictWriter(h, ks)
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print({q: v for q, v in r.items() if q not in ("case", "tier", "failure") and v not in (None, "")})
n = len(rows)
im = [r for r in rows if r["with_images"]]
se = [r for r in im if r["seen_tracks"]]
print(n, "cases;", len(im), "with image pairs;", len(se), "seen;", sum((r.get("usual") or 0) >= .45 for r in se), "with usual coherence of 0.45 or more on the best track;",
      sum((r.get("usual_icefree") or 0) >= .71 for r in se), "with 0.71 or more on ice-free pixels;", sum(r["usable_a"] for r in rows), "usable for Rule A")
print("products read:", len(glob.glob(str(C / "*" / "T*" / "2*.npz"))), "disk MB", sum(os.path.getsize(f) for f in glob.glob(str(C / "**" / "*"), recursive=True) if os.path.isfile(f)) // 10**6)
