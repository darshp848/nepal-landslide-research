"""Sign audit over all windows: glacier clusters must run downhill in both products and both orbit directions. No rule or threshold involved."""
import glob
import json
from collections import defaultdict

R = [json.load(open(f)) for f in sorted(glob.glob("./data/nisar/holdout/res/*.json"))]


def tab(rs, key, glacier, big=0.0):
    t = defaultdict(int)
    for r in rs:
        for c in (r.get(key) or {}).get("clusters", []):
            if (c["glacier_frac"] >= 0.8 if glacier else not c["is_glacier"]) and abs(c["los_down"]) >= 0.2 and c["mean_cm12"] >= big:
                t["+" if c["sign"] > 0 else "-", "away" if c["los_down"] > 0 else "toward"] += 1
    a, b, c, d = t["+", "away"], t["+", "toward"], t["-", "away"], t["-", "toward"]
    return f"down {a + d:4d} up {b + c:4d} OR {(a + .5) * (d + .5) / (b + .5) / (c + .5):7.2f} [+away {a}, +toward {b}, -away {c}, -toward {d}]"


for grp, f in (("ascending", lambda r: r["dirn"] == "A"), ("descending", lambda r: r["dirn"] == "D")):
    rs = [r for r in R if f(r)]
    for key in ("offset", "phase"):
        print(f"{grp:10s} {key:6s} glacier   {tab(rs, key, True)}")
        print(f"{grp:10s} {key:6s} off-ice   {tab(rs, key, False)}")
print()
for w in sorted({r["window"] for r in R}):
    rs = [r for r in R if r["window"] == w]
    print(f"{w:20s} {rs[0]['track']}{rs[0]['dirn']} {rs[0]['pol']} | offset, ice {tab(rs, 'offset', True)} | phase, ice {tab(rs, 'phase', True)} | phase, off ice {tab(rs, 'phase', False)}")
print()
for lo, hi in (("202606", "202607"), ("202608", "202609"), ("202610", "202612")):
    rs = [r for r in R if lo <= r["d1"][:6] <= hi]
    print(lo, hi, "phase off ice", tab(rs, "phase", False), "| persistent only", sum(c["sign"] * c["los_down"] > 0.2 and bool(c.get("persist")) and not c["is_glacier"] for r in rs for c in r["phase"]["clusters"]), "down",
          sum(c["sign"] * c["los_down"] < -0.2 and bool(c.get("persist")) and not c["is_glacier"] for r in rs for c in r["phase"]["clusters"]), "up")
