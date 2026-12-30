"""After H01d: are the signs right in the two Alaska windows now? Glacier clusters should run downhill. Also: where do the many uphill offset alerts come from? No rule involved."""
import csv
from collections import Counter

R = [r for r in csv.DictReader(open("./data/nisar/holdout/h01d/holdout_clusters.csv")) if r["region"] == "Alaska"]


def down(r):
    s = float(r["cm_per_12d"]) * float(r["los_down"])
    return None if abs(float(r["los_down"])) < 0.2 else "down" if s > 0 else "up"


for w in ("Alaska_ice1", "Alaska_ice2"):
    for det in ("offset", "phase"):
        q = [r for r in R if r["window"] == w and r["detector"] == det]
        ice, off = [r for r in q if float(r["glacier_frac"]) >= 0.8], [r for r in q if r["alert"] == "True"]
        print(w, q[0]["track"], det, "| on glaciers", dict(Counter(map(down, ice))), "| alerts off glaciers", dict(Counter(map(down, off))))
        if det == "offset":
            c = Counter((r["d1"], down(r)) for r in off)
            print("   by pair, down/up:", [(d, c[d, "down"], c[d, "up"]) for d in sorted({r["d1"] for r in off})])
            for k in ("down", "up"):
                s = [r for r in off if down(r) == k]
                if s:
                    m = lambda n: sorted(float(r[n]) for r in s)[len(s) // 2]  # noqa: E731
                    print(f"   {k}: median range change {m('cm_per_12d'):+.0f} cm per 12 d, elevation {m('elev'):.0f} m, slope {m('slope'):.0f}, area {m('area_km2'):.2f} km2, glacier share {m('glacier_frac'):.2f}, los_down {m('los_down'):+.2f}",
                          "| sign of range change", dict(Counter("+" if float(r["cm_per_12d"]) > 0 else "-" for r in s)))
