"""One displacement table from the result files: data/s1slc/displacement.csv. No new processing.
method 'frozen' = registered test (15_offset_scan.py); 'small chips' and 'summed' = exploratory, made after the frozen result was seen.
sd_m: frozen and small chips = robust scatter of matched control slopes; summed = scatter of same-size far areas whose match is as weak."""
import csv

import numpy as np

import rule
from s1 import D

LOS = {19: 0.93, 121: 0.95}
out = []


def add(tr, a, b, part, method, n, v, sd, note=""):
    out.append(dict(track=tr, start=a, end=b, days=rule.days(f"T{tr:03d}_{a}_{b}"), part=part, method=method, points=n,
                    range_m="" if v is None else round(v, 3), sd_m=round(sd, 3), smallest_detectable_m=round(3 * sd, 3),
                    above_3sd="" if v is None else abs(v) > 3 * sd, along_slope_m="" if v is None else round(v / LOS[tr], 3), note=note))


for f, meth in (("displacement_T019.csv", "frozen"), ("displacement_T019_small.csv", "small chips"), ("displacement_T121.csv", "frozen")):
    if (D / f).exists():
        for r in csv.DictReader(open(D / f)):
            add(int(r["track"]), r["start"], r["end"], r["part"], meth, r["points"], float(r["los_m"]) if r["los_m"] else None, float(r["control_sd_m"]),
                "" if r["los_m"] else "no result: fewer than 8 points matched")
if (D / "other_summers.csv").exists():
    have = {(o["track"], o["start"], o["end"], o["part"], o["method"]) for o in out}
    for r in csv.DictReader(open(D / "other_summers.csv")):
        t, a, b = r["pair"].split("_")
        for part in ("rock", "ice"):
            if (int(t[1:]), a, b, part, "frozen") not in have:
                v = r[f"{part}_m"]
                add(int(t[1:]), a, b, part, "frozen", r[f"{part}_points"], None if v == "nan" else float(v), float(r[f"{part}_smallest_detectable_m"]) / 3)
for f in sorted((D / "equal").glob("T*.npz")):
    t, a, b = f.stem.split("_")
    R = np.load(f)["R"]
    v = R[:, 0, 0] - np.nanmedian(R[2:, 0, 0])
    for i, part in enumerate(("rock", "ice")):
        q = R[2:, 0, 2] <= 1.15 * R[i, 0, 2]
        add(int(t[1:]), a, b, part, "summed", "", float(v[i]), 1.4826 * float(np.nanmedian(np.abs(v[2:][q]))),
            f"{np.nanmean(np.abs(v[2:]) >= abs(v[i])):.3f} of {len(v) - 2} far areas move as much")
out.sort(key=lambda r: (r["track"], r["start"], r["end"], r["part"], r["method"]))
with open(D / "displacement.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys())
    w.writeheader()
    w.writerows(out)
for r in out:
    if r["part"] == "rock":
        print(r["track"], r["start"], r["end"], r["method"], r["points"], r["range_m"], r["sd_m"], r["above_3sd"], r["note"])
print(len(out), "rows")
