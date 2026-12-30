"""Checks of the outside adviser's points (notes/codex_05_next.md) on `whichslope`. Written before any number below was seen by the coordinator.
Test asked for: later collapses of 1 km2 or more, filtered by size BEFORE repeats within 500 m are removed; nothing refitted.
What would change the adviser's mind: history ahead of BOTH maps with regions left out one at a time."""
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "./code/whichslope")
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
import w1_score as w

rng = np.random.default_rng(5)
SIZE = [c for c in w.cases.columns if "area" in c.lower()]
print("size columns", SIZE)
A = SIZE[0]
fits = {}
for reg in w.END:
    g = w.bg[w.bg.region == reg].reset_index(drop=True); wt = g.cell_km2.values.astype(float)
    c = w.cases[w.cases.region == reg]; e = c[c.year <= 2004]; l = c[c.year > 2004].copy()
    tree = cKDTree(e[["x", "y"]].values); dg = tree.query(g[["x", "y"]].values)[0]; l["d"] = tree.query(l[["x", "y"]].values)[0]
    a = wt[dg <= 2000].sum() / wt.sum(); ok = l.slope.values >= 30
    mB = w.fit(e, g, w.FB, np.random.default_rng(w.SEED)); mR = w.fit(e, g, w.FR, np.random.default_rng(w.SEED))
    for n, m, f in (("simple", mB, w.FB), ("regmap", mR, w.FR)):
        s = m.decision_function(g[f].values); r = np.array([w.rank_of(v, s, wt) for v in m.decision_function(l[f].values)])
        l[n] = (r <= a) & ok
    l["history"] = (l.d <= 2000) & ok; l["near500"] = (l.d <= 500) & ok; l["steep"] = ok
    fits[reg] = (l, a * wt.sum(), wt.sum(), wt[dg <= 500].sum())
    # shortest gap to ANY earlier event within 500 m, not only the nearest one in space
    gaps = [y - e.year.values[np.hypot(*(e[["x", "y"]].values - p).T) <= 500].max() for p, y, d in zip(l[["x", "y"]].values, l.year.values, l.d) if d <= 500]
    print(reg, "later within 500 m of a list event:", len(gaps), "| shortest gap", min(gaps), "| under 3 years", int(np.sum(np.array(gaps) < 3)), "| median", np.median(gaps))


def table(name, regs, lo, dedupe=True):
    L = pd.concat([(w.dedupe(fits[r][0][fits[r][0][A] >= lo]) if dedupe else fits[r][0][fits[r][0][A] >= lo]) for r in regs])
    ar = sum(fits[r][1] for r in regs) / sum(fits[r][2] for r in regs); b = L.block.unique(); G = {k: L[L.block == k] for k in b}; D = []
    for _ in range(1000):
        q = pd.concat([G[k] for k in rng.choice(b, len(b))]); D.append((q.history.mean() - q.simple.mean(), q.history.mean() - q.regmap.mean()))
    D = 100 * np.array(D); ci = lambda k: f"{np.percentile(D[:, k], 2.5):+.0f} to {np.percentile(D[:, k], 97.5):+.0f}"
    print(f"{name:34s} n {len(L):3d} on {ar:.1%}: history {L.history.sum():3d} ({L.history.mean():.0%}), simple {L.simple.sum():3d}, map {L.regmap.sum():3d} | minus simple {100*(L.history.mean()-L.simple.mean()):+.0f} ({ci(0)}) | minus map {100*(L.history.mean()-L.regmap.mean()):+.0f} ({ci(1)}) | within 500 m {L.near500.sum()}")


R = list(w.END)
print()
for lo in (0, .5, 1, 2):
    table(f"all regions, {lo} km2 or more", R, lo)
print("size first, repeats kept:"); table("1 km2 or more, every event", R, 1, False)
print("one region left out, 1 km2 or more:")
for r in R:
    table("  without " + r, [q for q in R if q != r], 1)
print("without Saint Elias (its search edge was drawn round all events):"); table("all sizes", ["GLBA", "CHU"], 0)
L = pd.concat([fits[r][0] for r in R]); yrs = {r: w.END[r] - 2004 for r in R}
exp = sum(fits[r][2] * yrs[r] for r in R); ein = sum(fits[r][3] * yrs[r] for r in R)
print(f"\nrates per 1,000 km2 a year: all 221 / steep ground {1000*len(L)/exp:.2f}; only the {L.steep.sum()} on steep ground {1000*L.steep.sum()/exp:.2f}; within 500 m {1000*L.near500.sum()/ein:.0f}")
