"""KNOX01: do large slope collapses cluster within weeks and 100 km? Rule: data/gaps/KNOX01.md (hashed first).

Clarification written after seeing only the list of event types, before counting any pair:
KEEP a type that names rock, ice fall or avalanche, landslide, debris avalanche, debris slide or debris fall.
LEAVE OUT any type naming: experiment, iceberg, mine, dam, submarine, lahar, pyroclastic, explosion, flank collapse;
and types that are only snow avalanche, debris flow or outburst flood.
The database has no field for what set an event off, so storm and earthquake series are handled by the 3-day rule only.
"""
import csv, datetime as dt, math, pathlib, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
BAD = ("experiment", "iceberg", "mine", "dam ", "submarine", "lahar", "pyroclastic", "explosion", "flank collapse")
GOOD = ("rock", "ice fall", "ice avalanche", "ice and", "landslide", "debris avalanche", "debris slide", "debris fall")
N, SEED = 10000, 20261224


def km(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def load():
    out = []
    for r in list(csv.DictReader(open(ROOT / "data/gaps/esec/Events.csv", encoding="utf-8-sig", errors="replace")))[1:]:
        t = r["Type"].lower() + " "
        if any(b in t for b in BAD) or not any(g in t for g in GOOD):
            continue
        try:
            d = dt.datetime.fromisoformat(r["StartTime"][:10])
            la, lo = float(r["Latitude"]), float(r["Longitude"])
        except ValueError:
            continue
        if not 1980 <= d.year <= 2025:
            continue
        out.append((d, la, lo, float(r["Volume"] or "nan"), r["Name"], r["Country"]))
    return sorted(out)


def episodes(ev):
    keep, last = [], []
    for e in ev:  # a series continues while the next event is within 3 days and 100 km of any member
        hit = [s for s in last if (e[0] - s[-1][0]).days <= 3 and any(km(e[1], e[2], m[1], m[2]) <= 100 for m in s)]
        if hit:
            hit[0].append(e)
        else:
            last.append([e]); keep.append(e)
    return keep


def regions(D, step=300):
    n = len(D); lab = -np.ones(n, int); k = 0
    for i in range(n):
        if lab[i] < 0:
            todo = [i]; lab[i] = k
            while todo:
                j = todo.pop()
                for m in np.where((D[j] <= step) & (lab < 0))[0]:
                    lab[m] = k; todo.append(m)
            k += 1
    return lab


def run(ep, days=60, far=100, by_region=True, n=N):
    la, lo = np.array([e[1] for e in ep]), np.array([e[2] for e in ep])
    yr = np.array([e[0].year for e in ep]); doy = np.array([e[0].timetuple().tm_yday for e in ep])
    D = km(la[:, None], lo[:, None], la[None], lo[None])
    I, J = np.where(np.triu((D > 5) & (D <= far), 1))
    true = np.array([e[0].toordinal() for e in ep])
    found = int((np.abs(true[I] - true[J]) <= days).sum())
    lab = regions(D) if by_region else np.zeros(len(ep), int)
    groups = [np.where(lab == g)[0] for g in range(lab.max() + 1)]
    rng = np.random.default_rng(SEED); sim = np.empty(n)
    for s in range(n):
        y = yr.copy()
        for g in groups:
            if len(g) > 1:
                y[g] = yr[rng.permutation(g)]
        t = y * 365.25 + doy
        sim[s] = (np.abs(t[I] - t[J]) <= days).sum()
    return found, sim, len(I), I, J, true


def poisson_ci(k):
    """Exact 95 % interval of a count, by bisection."""
    def cdf(x, m):
        return sum(math.exp(-m + i * math.log(m) - math.lgamma(i + 1)) for i in range(x + 1)) if m > 0 else 1.0
    def solve(f):
        a, b = 1e-9, 10.0 * (k + 5)
        for _ in range(80):
            c = (a + b) / 2
            a, b = (c, b) if f(c) else (a, c)
        return a
    lo = 0.0 if k == 0 else solve(lambda m: 1 - cdf(k - 1, m) < 0.025)
    return lo, solve(lambda m: cdf(k, m) > 0.025)


def main():
    ev = load(); ep = episodes(ev)
    print(f"events kept {len(ev)}, episodes {len(ep)}")
    rows = []
    def show(name, e, **k):
        found, sim, near, *_ = r = run(e, **k)
        m = sim.mean(); p = (np.sum(sim >= found) + 1) / (len(sim) + 1); lo, hi = poisson_ci(found)
        ratio = [x / m if m else float("nan") for x in (found, lo, hi)]
        rows.append([name, len(e), near, found, round(m, 2), np.percentile(sim, 97.5), round(p, 4), *[round(x, 2) for x in ratio]])
        print(f"{name:38s} n={len(e):3d} near pairs={near:4d} found={found:3d} chance={m:6.2f} (97.5 %: {np.percentile(sim,97.5):.0f}) p={p:.4f} ratio={ratio[0]:.2f} ({ratio[1]:.2f}-{ratio[2]:.2f})", flush=True)
        return r
    main_r = show("MAIN 60 days, 100 km, by region", ep)
    show("60 days, 100 km, all regions shuffled", ep, by_region=False)
    for d in (30, 120):
        show(f"{d} days, 100 km", ep, days=d)
    for f in (50, 200):
        show(f"60 days, {f} km", ep, far=f)
    big = episodes([e for e in ev if e[3] >= 1e6])
    show("1 million m3 or more", big)
    found, sim, near, I, J, t = main_r
    for i, j in zip(I, J):
        if abs(t[i] - t[j]) <= 60:
            print("  pair:", ep[i][0].date(), ep[i][4][:34], "|", ep[j][0].date(), ep[j][4][:34], "|", ep[i][5])
    with open(ROOT / "data/gaps/knox01.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow("test episodes near_pairs found chance chance_975 p ratio lo hi".split()); w.writerows(rows)


if __name__ == "__main__":
    sys.exit(main())
