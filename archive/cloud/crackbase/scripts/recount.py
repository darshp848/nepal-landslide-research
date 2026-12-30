"""Recount the main numbers from tables/scores_all_tiles.csv. Python standard library only.
Run: python3 scripts/recount.py   (from the crackbase folder)"""
import csv, math, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(root / "tables/scores_all_tiles.csv")))
def wilson(k, n, z=1.959964):
    p = k/n; c = (p+z*z/2/n)/(1+z*z/n); w = z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n)
    return f"{k}/{n} = {100*p:.1f} % ({100*max(0,c-w):.1f} to {100*(c+w):.1f})"
ok = [r for r in rows if "U" not in (r["score_pass1"], r["score_pass2"])]
print("tiles", len(rows), "readable in both passes", len(ok))
for s, name in zip("ABCDEF", ["open crack","trench","fresh scar","bulged foot","fresh colour change","offset"]):
    one = [s in r["score_pass1"] for r in ok]; two = [s in r["score_pass2"] for r in ok]; n = len(ok)
    po = sum(a==b for a, b in zip(one, two))/n; a, b = sum(one)/n, sum(two)/n; pe = a*b+(1-a)*(1-b)
    kappa = f"{(po-pe)/(1-pe):.2f}" if pe < 1 else "not defined"
    both = [x and y for x, y in zip(one, two)]
    out = [wilson(sum(f for f, r in zip(both, ok) if r["failed"]==g), sum(r["failed"]==g for r in ok)) for g in "10"]
    print(f"{name:20s} failed {out[0]:32s} standing {out[1]:32s} kappa {kappa}")
