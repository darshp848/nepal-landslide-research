"""How many matched controls exist per track (terrain only, no radar data read)."""
import numpy as np

import controls
import rule

T = rule.terrain()
for tr in (19, 121):
    t = controls.table(tr)
    print(tr, "source", {k: round(float(v), 2) for k, v in t["src"].items()}, "| controls", t["n"], "| independent areas ~", round(t["independent"], 1),
          "| beyond 5 km", int((T["dist"][t["rr"], t["cc"]] > 5000).sum()))
    s, c = controls.stat(np.ones(T["h"].shape), tr, np.sum, "ice")
    r, _ = controls.stat(np.ones(T["h"].shape), tr, np.sum, "rock")
    print("   visible source cells rock / ice", r, s)
