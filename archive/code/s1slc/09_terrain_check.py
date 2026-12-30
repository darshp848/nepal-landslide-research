"""Build the 80 m terrain layers and the matched-cell index; print scanned areas (source blanked)."""
import time

import numpy as np

import rule

t = time.time()
T = rule.terrain()
print("terrain", T["h"].shape, f"{time.time() - t:.0f} s", "rgi share", round(float((T["rgi"] >= .5).mean()), 3))
for tr in (19, 121, 85):
    v = T[f"vis{tr}"] >= .5
    e = (T["slope"] >= 25) & (T["dist"] > 5000)
    s = T["src"] >= .5
    print(tr, "steep cells km2", round(e.sum() * rule.KM2), "visible", round((e & v).sum() * rule.KM2),
          "off glacier", round((e & v & (T["rgi"] < .5)).sum() * rule.KM2), "| source cells", int(s.sum()), "visible", int((s & v).sum()),
          "source rgi share", round(float(T["rgi"][s].mean()), 2))
for tr in (19, 121):
    i, n = rule.matched(tr)
    print(tr, "matched index", n.shape, f"{time.time() - t:.0f} s")
