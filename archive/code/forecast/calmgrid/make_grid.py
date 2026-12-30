"""Settings for a map of warning success against how often, and how strongly, creeping slopes speed up and calm down.

Everything but the three episode numbers stays as in the frozen settings of 23 December 2026.
"""
import csv
import hashlib
import json
import pathlib

H = pathlib.Path(__file__).resolve().parent
SRC = H.parents[2] / "data/cloud/forecastsim/forecastsim_all (1)/forecastsim"
s = json.loads((SRC / "settings_sim2.json").read_text(encoding="utf-8"))
grid = {}
for rate in (0.01, 0.03, 0.1, 0.3, 1.0, 4.0):
    for size in (2.0, 3.0, 5.0, 10.0):
        grid[f"r{rate:g}_x{size:g}"] = {"episode_rate_per_yr": rate, "episode_R_median": size, "episode_R_sigma_ln": 0.9}
s["scenarios"] = {**grid, "base": {}, "episodes_monitored_sites": s["scenarios"]["episodes_monitored_sites"]}
s["_comment"] = "Calm-down grid, 24 December 2026. base and episodes_monitored_sites repeat the frozen run as a check."
(H / "settings_sim2.json").write_text(json.dumps(s, indent=1), encoding="utf-8", newline="\n")
(H / "sim2.py").write_bytes((SRC / "sim2.py").read_bytes())
(H / "prior.json").write_bytes((SRC / "prior.json").read_bytes())
with open(H / "cases.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f, lineterminator="\n").writerows([["sc"]] + [[k] for k in s["scenarios"]])
for n in ("settings_sim2.json", "sim2.py"):
    print(n, hashlib.sha256((H / n).read_bytes()).hexdigest()[:16])
print(len(s["scenarios"]), "scenarios")
