import csv
from itertools import product
from pathlib import Path

import numpy as np


def table(rows):
    counts = np.zeros((2, 2), dtype=int)
    for r in rows:
        counts[int(r["early"]), int(r["late"])] += 1
    return counts


def rates(t):
    p0, p1 = t[:, 1] / t.sum(axis=1)
    return p1, p0, p1 - p0, p1 / p0 if p0 else "NA"


def standardized(tables):
    weights = [t[1].sum() for t in tables]
    return np.average([rates(t)[:3] for t in tables], axis=0, weights=weights)


def emit(*values):
    print(",".join(str(v) for v in values))


synthetic = [dict(early=e, late=l) for e, l in product(range(2), repeat=2)
             for _ in range(1 + 2 * e + l)]
assert table(synthetic).tolist() == [[1, 2], [3, 4]]
with Path(__file__).with_name("radar_screen.csv").open(
        encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 11401
keys = "ice_free early_quality late_quality early_limit late_limit".split()
a = [r for r in rows if all(r[k] == "1" for k in keys)]
b = [r for r in a if r["prior_search_absent"] == "1"]
assert all(r[k] in ("0", "1") for r in a for k in ("early", "late", "all_years"))
assert [table([r for r in a if r["all_years"] == flag])[1].tolist()
        for flag in ("1", "0")] == [[80, 426], [46, 5]]
c, d = ([r for r in b if r["all_years"] == flag] for flag in ("1", "0"))
emit("sample,n,e0l0,e0l1,e1l0,e1l1,p1,p0,diff,rr")
for name, group in zip("abcd", (a, b, c, d)):
    t = table(group)
    emit(name, len(group), *t.ravel(), *rates(t))

emit("late,retained,early_positive,fraction")
for late in (0, 1):
    kept, total = table(c)[1, late], table(b)[1, late]
    emit(late, kept, total, kept / total)

blocks = {k: table([r for r in b if r["block"] == k])
          for k in sorted({r["block"] for r in b})}
common = {k: t for k, t in blocks.items() if t.sum(axis=1).all()}
emit("block,e0l0,e0l1,e1l0,e1l1,weight,diff,omit_p1,omit_p0,omit_diff")
for k, t in blocks.items():
    omit = standardized([v for j, v in common.items() if j != k])
    emit(k, *t.ravel(), t[1].sum() if k in common else 0,
         rates(t)[2] if k in common else "NA", *omit)
emit("matched_p1,matched_p0,matched_diff")
emit(*standardized(list(common.values())))

rng = np.random.default_rng(20261230)
overlap = np.zeros(20000, dtype=int)
for t in blocks.values():
    overlap += rng.hypergeometric(*t.sum(axis=0)[::-1], t[1].sum(), size=len(overlap))
emit("observed,sim_mean,q025,q975")
emit(table(b)[1, 1], overlap.mean(), *np.quantile(overlap, [0.025, 0.975]))

weights = [t[1].sum() for t in common.values()]
diffs = [rates(t)[2] for t in common.values()]
flips = np.array([np.average(signs * np.array(diffs), weights=weights)
                  for signs in product([-1, 1], repeat=len(diffs))])
emit("patterns,min,q025,q975,max,at_least_observed_abs")
emit(len(flips), flips.min(), *np.quantile(flips, [0.025, 0.975]), flips.max(),
     sum(abs(flips) >= abs(standardized(list(common.values()))[2])))
