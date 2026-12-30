"""whichslope, after the frozen run. (a) rolling side result named in the frozen rule; (b)-(d) added afterwards, exploratory; figure."""
import sys
sys.path.insert(0, "./code/whichslope")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import w1_score as w

OUT = w.OUT
rng = np.random.default_rng(w.SEED)
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


# (a) rolling: each event from 2005 on judged against all events of earlier years
say("== (a) rolling, H2 = within 2 km of any event of an earlier year; scored events 2005 on, deduplicated as frozen")
tot_in = tot_n = 0
expo_in = expo_all = 0.0
for reg, end in w.END.items():
    g = w.bg[w.bg.region == reg]
    gx, wt = g[["x", "y"]].values, g.cell_km2.values.astype(float)
    c = w.cases[w.cases.region == reg]
    late = w.dedupe(c[c.year > 2004])
    n_in = 0
    for _, r in late.iterrows():
        e = c[c.year < r.year]
        d = cKDTree(e[["x", "y"]].values).query([r.x, r.y])[0]
        n_in += int(d <= 2000 and r.slope >= 30)
    for yr in range(2005, end + 1):
        e = c[c.year < yr]
        d = cKDTree(e[["x", "y"]].values).query(gx)[0]
        expo_in += wt[d <= 2000].sum()
        expo_all += wt.sum()
    say(f"{reg}: {n_in} of {len(late)} later events inside")
    tot_in += n_in
    tot_n += len(late)
say(f"pooled: {tot_in} of {tot_n} = {tot_in/tot_n:.2f}; mean list share of searched ground {expo_in/expo_all:.3f}")

# (b) same scar: within 500 m of a list-making event (main split), no deduplication, with year gaps
say("\n== (b) exploratory: ground within 500 m of a list-making event (<= 2004); later events NOT deduplicated")
k_in = k_all = 0
a_in = a_all = 0.0
gaps = []
for reg, end in w.END.items():
    g = w.bg[w.bg.region == reg]
    wt = g.cell_km2.values.astype(float)
    c = w.cases[w.cases.region == reg]
    early, late = c[c.year <= 2004], c[c.year > 2004]
    tree = cKDTree(early[["x", "y"]].values)
    dg = tree.query(g[["x", "y"]].values)[0]
    dl, il = tree.query(late[["x", "y"]].values)
    inside = (dl <= 500) & (late.slope.values >= 30)
    gaps += list(late.year.values[dl <= 500] - early.year.values[il[dl <= 500]])
    yrs = end - 2004
    say(f"{reg}: list {wt[dg<=500].sum():.1f} km2 ({wt[dg<=500].sum()/wt.sum():.3f} of searched); {int(inside.sum())} of {len(late)} later events inside (all listed events)")
    k_in += int(inside.sum()); k_all += len(late)
    a_in += wt[dg <= 500].sum() * yrs; a_all += wt.sum() * yrs
lo, hi = w.pois_ci(k_in, a_in)
say(f"pooled: {k_in} of {k_all} = {k_in/k_all:.2f}; rate inside {1000*k_in/a_in:.0f} ({1000*lo:.0f}-{1000*hi:.0f}) per 1,000 km2 a year; all searched ground {1000*k_all/a_all:.1f}")
gaps = np.array(gaps)
say(f"years between a later event and the list event within 500 m: median {np.median(gaps):.0f}, min {gaps.min()}, share under 3 years {np.mean(gaps<3):.2f}, n {len(gaps)}")

# how many later events are within 500 m of another later event (removed by the frozen dedupe)
for reg in w.END:
    c = w.cases[(w.cases.region == reg) & (w.cases.year > 2004)]
    say(f"{reg}: later events {len(c)}, after 500 m dedupe {len(w.dedupe(c))}")

# (c) what carries R: terrain only, ice only (main split), share of later events in top 5 % and at H2 area
say("\n== (c) exploratory: parts of the region's own map, main split, pooled share of later events")
FT = ["slope", "slope250", "relief1k", "tpi1k", "curv", "north", "east", "elev_z", "rk_meta", "rk_plut", "rk_volc"]
FI = ["dist_ice", "icefrac"]
FL = ["rk_meta", "rk_plut", "rk_volc", "north", "east"]
res = {k: [] for k in ("terrain", "ice", "rock+aspect")}
aH = []
for reg in w.END:
    g = w.bg[w.bg.region == reg].reset_index(drop=True)
    wt = g.cell_km2.values.astype(float)
    c = w.cases[w.cases.region == reg]
    early, late = c[c.year <= 2004], w.dedupe(c[c.year > 2004])
    dg = cKDTree(early[["x", "y"]].values).query(g[["x", "y"]].values)[0]
    a = wt[dg <= 2000].sum() / wt.sum()
    for name, feats in (("terrain", FT), ("ice", FI), ("rock+aspect", FL)):
        m = w.fit(early, g, feats, np.random.default_rng(w.SEED))
        sg, sl = m.decision_function(g[feats].values), m.decision_function(late[feats].values)
        r = np.array([w.rank_of(s, sg, wt) for s in sl])
        r[late.slope.values < 30] = 1
        res[name].append(pd.DataFrame({"r": r, "a": a}))
for name, v in res.items():
    d = pd.concat(v)
    say(f"{name}: top 5 % {np.mean(d.r<=0.05):.2f}; top 10 % {np.mean(d.r<=0.10):.2f}; at the H2 area {np.mean(d.r<=d.a):.2f}")

open(OUT + "after_the_fact.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")

# figure: share of later events inside against share of searched ground watched, main split, pooled
ev = pd.read_csv(OUT + "later_events_scored.csv")
ev = ev[ev.split == "main"]
qs = np.r_[0.002, np.arange(0.01, 1.001, 0.01)]
fig, ax = plt.subplots(figsize=(7, 5.2), dpi=150)
blocks = ev.block.unique()
grp = {b: ev[ev.block == b] for b in blocks}
for k, lab, col in (("rH", "Near an earlier collapse", "#b2182b"), ("rR", "Region's own map of terrain and ice", "#2166ac"), ("rB", "Steepness and height", "#4d4d4d")):
    y = np.array([(ev[k] <= q).mean() for q in qs])
    boot = np.array([[(b[k] <= q).mean() for q in qs] for b in (pd.concat([grp[x] for x in rng.choice(blocks, len(blocks))]) for _ in range(400))])
    ax.fill_between(100 * qs, 100 * np.quantile(boot, 0.025, 0), 100 * np.quantile(boot, 0.975, 0), color=col, alpha=0.13, lw=0)
    ax.plot(100 * qs, 100 * y, color=col, lw=2, label=lab)
ax.plot([0, 100], [0, 100], color="k", lw=0.8, ls=":", label="No skill")
ax.set_xlim(0, 40)
ax.set_ylim(0, 80)
ax.set_xlabel("Share of searched steep ground on the watch list (%)")
ax.set_ylabel("Share of later collapses inside (%)")
ax.set_title("Lists made from 1984-2004, scored on 161 collapses from 2005 on\nthree Alaskan surveys pooled; bands: 95 %", fontsize=10)
ax.legend(frameon=False, loc="upper left")
ax.grid(alpha=0.25)
fig.tight_layout()
fig.savefig("./figures/whichslope.png")
print("n later events main", len(ev))
