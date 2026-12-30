"""Independent check of `whichslope`: do later collapses fall near earlier ones? Written without reading the adviser's code."""
import csv, pathlib, sys
import numpy as np

R = pathlib.Path(__file__).resolve().parents[2]
F = R / "data/cloud/pastplaces/pastplaces_all/frozen"


def rd(n):
    return list(csv.DictReader(open(F / n, encoding="utf-8-sig")))


def nums(rows, k):
    out = []
    for r in rows:
        try:
            out.append(float(r[k]))
        except (ValueError, TypeError):
            out.append(np.nan)
    return np.array(out)


C, K = rd("cases.csv"), rd("controls.csv")
C = [r for r in C if r["region"] in ("STE", "GLBA", "CHU", "CHUG", "CHUGACH")] or C
print("cases by region", {g: sum(r["region"] == g for r in C) for g in {r["region"] for r in C}})
print("controls by region", {g: sum(r["region"] == g for r in K) for g in {r["region"] for r in K}})


def dist(a, b):  # km, local metres if x,y are metres in one projection per region
    return np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]) / 1000


rng = np.random.default_rng(7)
tot = {}
for g in sorted({r["region"] for r in C}):
    c = [r for r in C if r["region"] == g]; k = [r for r in K if r["region"] == g]
    if len(c) < 30 or len(k) < 100:
        continue
    cx, kx = np.c_[nums(c, "x"), nums(c, "y")], np.c_[nums(k, "x"), nums(k, "y")]
    y = nums(c, "year"); split = 2004
    old, new = y <= split, y > split
    dn = dist(cx[new], cx[old]); near = dn.min(1); kn = dist(kx, cx[old]).min(1)
    gap = y[new] - y[old][dn.argmin(1)]
    ez = nums(c, "elev"); ke = nums(k, "elev")
    # chance level 1: random steep ground. chance level 2: controls matched on height and distance to ice of the later cases
    cf = np.c_[nums(c, "elev"), nums(c, "slope"), nums(c, "dist_ice"), nums(c, "relief1k")][new]
    kf = np.c_[nums(k, "elev"), nums(k, "slope"), nums(k, "dist_ice"), nums(k, "relief1k")]
    sd = np.nanstd(kf, 0); m = []
    for q in cf:
        d = np.nansum(((kf - q) / sd) ** 2, 1); m.append(np.argsort(d)[:50])
    print(f"\n{g}: earlier {old.sum()}, later {new.sum()}, controls {len(k)}")
    for lim in (0.25, 0.5, 1, 2, 5):
        s = near <= lim; mt = np.array([np.mean(kn[i] <= lim) for i in m])
        print(f"  within {lim:>4} km: later {s.sum():3d}/{len(s)} = {s.mean():.1%}; random steep {np.mean(kn <= lim):.1%}; look-alike ground {mt.mean():.1%}; "
              f"without repeats inside 2 years {np.mean(s & (gap > 2)):.1%}; median gap {np.median(gap[s]) if s.any() else float('nan'):.0f} y")
        a = tot.setdefault(lim, [0, 0, 0.0, 0.0, 0]); a[0] += s.sum(); a[1] += len(s); a[2] += np.mean(kn <= lim) * len(s); a[3] += mt.sum(); a[4] += (s & (gap > 2)).sum()
print("\nALL REGIONS")
for lim, (h, n, r, l, late) in tot.items():
    # bootstrap over later events only
    b = rng.binomial(n, h / n, 5000) / n
    print(f"  within {lim:>4} km: {h}/{n} = {h/n:.1%} ({np.percentile(b,2.5):.0%}-{np.percentile(b,97.5):.0%}); random steep {r/n:.1%} (ratio {h/r:.1f}); look-alike {l/n:.1%} (ratio {h/max(l,1e-9):.1f}); repeats over 2 y apart {late}/{n}")
sys.exit(0)
