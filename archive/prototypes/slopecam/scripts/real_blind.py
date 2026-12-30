"""Compares the program's CANNOT_SEE with pictures judged by eye:  real_blind.py work/real_judge.json"""
import json, os, sys
o = json.load(open(sys.argv[1]))
lab = dict(l.strip().split(": ") for l in open(os.path.join(os.path.dirname(__file__), "..", "results", "real_hidden_by_eye.txt")) if l[0] != "#")
H, U = set(lab["hidden"].split()), set(lab["unsure"].split())
for k, lg in o["logs"].items():
    a = [(f[8:13], l) for f, l in zip(o["files"], lg) if f.startswith("2015-09")]
    h = [l["state"] == "CANNOT_SEE" for n, l in a if n in H]
    c = [(n, l["clear"]) for n, l in a if n not in H | U and l["state"] == "CANNOT_SEE"]
    print(f"{k}: hidden pictures called CANNOT_SEE {sum(h)} of {len(h)}; other pictures called CANNOT_SEE {len(c)} of {len([1 for n, _ in a if n not in H | U])}:", " ".join(f"{n}({x:.2f})" for n, x in c))
