#!/usr/bin/env python3
"""Runs the unchanged sim.py (v1) with only its CSV writer replaced: python run_v1_fixed.py SIM_DIR OUT N"""
import csv, os, sys
sys.path.insert(0, sys.argv[1])
import sim
def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path + ".part", "w", newline="") as f:
        w = csv.DictWriter(f, keys, restval=""); w.writeheader(); w.writerows(rows)
    os.replace(path + ".part", path)
sim.write_csv = write_csv
sys.argv = ["sim.py", "--prior", os.path.join(sys.argv[1], "prior.json"), "--out", sys.argv[2], "--n-fail", sys.argv[3],
            "--n-creep", sys.argv[3], "--scenarios", "base", "--seed", "20261223"]
sim.main()
