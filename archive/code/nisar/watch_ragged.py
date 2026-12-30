"""R06: the scatter check on the neighbours of the event windows. Rule: data/nisar/rules/R06_ragged_readings.md. Reads saved readings only."""
import glob
import json

import numpy as np

O = "./data/nisar/holdout/watch"
G = [json.load(open(f)) for f in sorted(glob.glob(f"{O}/goff/Event_*.json"))]
out = {}


def line(name, gs):
    q = [(r["down"], r["mad"]) for g in gs for r in g["rows"] or [] if "down" in r]
    if not q:
        return
    v, m = np.array(q).T
    k = m <= 30
    r = dict(n=len(v), kept=float(k.mean()), down=int((v >= 40).sum()), up=int((v <= -40).sum()), down_ok=int((v[k] >= 40).sum()), up_ok=int((v[k] <= -40).sum()), n_ok=int(k.sum()),
             down20=int((v >= 20).sum()), up20=int((v <= -20).sum()), down20_ok=int((v[k] >= 20).sum()), up20_ok=int((v[k] <= -20).sum()))
    out[name] = r
    print(f"{name:22s} readings {r['n']:5d} | 40 cm: down {r['down']} ({100 * r['down'] / r['n']:.2f} %), up {r['up']} | with the check: kept {100 * r['kept']:.1f} %, down {r['down_ok']} ({100 * r['down_ok'] / max(1, r['n_ok']):.3f} %), "
          f"up {r['up_ok']} | 20 cm: {r['down20']}/{r['up20']} -> {r['down20_ok']}/{r['up20_ok']}")
    return r


for w in sorted({g["window"] for g in G}):
    line(w, [g for g in G if g["window"] == w])
r = line("test, without Langtang", [g for g in G if "Langtang" not in g["window"]])
a, b = r["down"] / r["n"], r["down_ok"] / r["n_ok"]
if r["down"] + r["up"] < 10:
    print("TOO WEAK: fewer than 10 readings of 40 cm without the check")
else:
    print("CONFIRMED" if r["kept"] >= 0.9 and b <= 0.001 and b <= a / 5 else "NOT CONFIRMED", f"kept {r['kept']:.3f}, {100 * a:.2f} % -> {100 * b:.3f} %")
json.dump(out, open(f"{O}/watch_ragged.json", "w"), indent=1)
