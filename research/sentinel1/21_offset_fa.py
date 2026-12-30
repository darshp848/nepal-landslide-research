"""How often do matched control slopes pass the frozen offset test? (Counting step only: thresholds are those of 15_offset_scan.py.)
A slope passes one pair if |median range offset - control median| > 3 x robust control sd with >= 8 points; it alarms if it passes two
consecutive pairs with the same sign. Controls overlap, so the count of independent areas is given too.
Also writes displacement.csv: rock and ice, per pair, metres in line of sight and along the slope.
Usage: 21_offset_fa.py [folder] track"""
import csv
import importlib
import sys

import numpy as np

import controls
import rule
from s1 import D

S = importlib.import_module("15_offset_scan")
T = S.T
tr = int(sys.argv[-1])
folder = D / (sys.argv[1] if len(sys.argv) > 2 else "offmap")
LOS = {19: 0.93, 121: 0.95}[tr]  # line-of-sight lengthening per metre of straight downslope motion, from 05_geometry.py
FULL = {2026: ["20260625", "20260707", "20260719", "20260731", "20260812", "20260824"] if tr == 19 else
        ["20260702", "20260714", "20260726", "20260807", "20260819"]}
rows, t = [], controls.table(tr)
hits = {}
files = sorted(f for f in folder.glob(f"T{tr:03d}_2*.npz") if "inj" not in f.stem)
for f in files:
    rg = S.clean(f)[0]
    for part in ("rock", "ice"):
        s, c = controls.stat(rg, tr, np.median, part, min_cells=S.MIN)
        g = np.isfinite(c)
        if g.sum() < 6:
            continue
        md = np.median(c[g])
        sd = 1.4826 * np.median(np.abs(c[g] - md))
        n, _ = controls.stat(np.where(np.isfinite(rg), 1.0, np.nan), tr, np.sum, part, min_cells=1)
        hits[f.stem[5:], part] = (np.where(np.abs(c - md) > 3 * sd, np.sign(c - md), 0), g, (np.sign(s - md) if np.isfinite(s) and abs(s - md) > 3 * sd else 0), np.isfinite(s))
        d = f.stem[5:].split("_")
        rows.append(dict(track=tr, chip=folder.parent.name if folder.parent != D else "frozen", start=d[0], end=d[1], days=rule.days(f.stem), part=part,
                         points=0 if np.isnan(n) else int(n), los_m=round(float(s - md), 3) if np.isfinite(s) else "", control_sd_m=round(float(sd), 3),
                         smallest_detectable_m=round(3 * float(sd), 3), detected=bool(hits[f.stem[5:], part][2]),
                         downslope_m=round(float(s - md) / LOS, 3) if np.isfinite(s) else "",
                         controls_used=int(g.sum()), controls_passing=int((hits[f.stem[5:], part][0] != 0).sum())))
for r in rows:
    print(r)
seqs = [[a + "_" + b for a, b in zip(v[:-1], v[1:])] for v in FULL.values()]
for part in ("rock", "ice"):
    for sq in seqs:
        ev = np.zeros(len(t["rr"]), bool)
        use = np.zeros(len(t["rr"]), bool)
        for p, q in zip(sq[:-1], sq[1:]):
            if (p, part) not in hits or (q, part) not in hits:
                continue
            a, b = hits[p, part], hits[q, part]
            ok = a[1] & b[1]
            al = ok & (a[0] != 0) & (a[0] == b[0])
            ev |= al
            use |= ok
            print(f"{part:4s} {p} then {q}: controls alarming {al.sum()} of {ok.sum()}; source alarm {bool(a[2] != 0 and a[2] == b[2])}")
        print(f"{part:4s} any two-pair alarm in the season: {ev.sum()} of {use.sum()} controls ({ev.sum() / max(use.sum(), 1):.2f}); about {t['independent']:.0f} independent areas in the full scene")
fn = D / f"displacement_T{tr:03d}{'' if folder.parent == D else '_' + folder.parent.name}.csv"
with open(fn, "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
