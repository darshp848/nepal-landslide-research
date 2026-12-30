"""Exploratory arithmetic for notes/crossfield_papers.md. Uses only counts printed in published papers; no new data.
usage: python code/runlocal.py code/papers/xfield.py"""
from math import comb
# 1. Meena (Research Square, preprint): 101 validated zones, one is the later source, flagged in 3 of 5 pairs
zones, hits = 101, 1
ppv = hits / zones
print(f"watch every zone: PPV {ppv:.2%}; prior odds 1:{(zones - hits) // hits}")
for tol in (0.5, 0.25):                                   # share of actions allowed to be in vain
    need = ((1 - tol) / tol) / (hits / (zones - hits))
    print(f"  in-vain share <= {tol:.0%}: the second stage needs a likelihood ratio of {need:.0f}")
print("net benefit per 1000 zones, watch all 101 (false watches weighted by odds of the threshold):")
for pt in (0.001, 0.005, 0.00990, 0.02, 0.05, 0.5):
    nb = hits / zones - (zones - hits) / zones * pt / (1 - pt)
    print(f"  threshold {pt:.2%} (miss worth {(1 - pt) / pt:.0f} false watches): {1000 * nb:+.1f}")
# 2. m-of-5 persistence rule on Meena's printed counts of zones by number of pairs flagged
n = {2: 4, 3: 33, 4: 60, 5: 4}; assert sum(n.values()) == zones
for m in (2, 3, 4, 5):
    print(f"flagged in >= {m} of 5 pairs: {sum(v for k, v in n.items() if k >= m)} zones kept; source {'kept' if m <= 3 else 'LOST'}")
# 3. Sedongpu geophone alarms, May-December 2022 (Yang et al. 2023): 12 crossings, 3 not debris flows
k, N = 3, 12
cdf = lambda p, lo, hi: sum(comb(N, i) * p**i * (1 - p)**(N - i) for i in range(lo, hi + 1))
def solve(f, target):
    a, b = 0.0, 1.0
    up = f(1.0) > f(0.0)
    for _ in range(80):
        c = (a + b) / 2
        if (f(c) < target) == up: a = c
        else: b = c
    return a
lo, hi = solve(lambda p: cdf(p, k, N), 0.025), solve(lambda p: cdf(p, 0, k), 0.025)
post = sum(comb(N + 1, i) for i in range(0, k + 1)) / 2**(N + 1)     # P(Beta(k+1, N-k+1) > 0.5), flat prior
print(f"Sedongpu false-alarm ratio {k}/{N} = {k / N:.0%}, exact 95 % interval {lo:.1%}-{hi:.1%}; P(ratio > 50 %) = {post:.1%} (flat prior)")
