"""Rule B, taken unchanged from notes/s1_recheck_main.md (SHA-256 in registered_coherence.md), on the same products as Rule A.
56 lines of glue: 'rule_b.py run [seconds]' writes coh/results_b.csv and coh/ordinary_b.csv.

Alarm in a 12-day pair when both hold:
1. mean coherence of the slope is at least 0.40 below the median of its own other 12-day pairs from the same two months, all years available (at least 6 pairs)
2. fewer than 1 % of similar places (slope +-8 deg, height +-500 m, ice-free, visible, same scene) dropped by 0.30 or more in that pair."""
import csv
import importlib
import json
import sys
import time
import warnings

import numpy as np

import coh_lib as L

warnings.filterwarnings("ignore", category=RuntimeWarning)
OWN, SIDE, SHARE, MIN_PAIRS, SLOPE, HEIGHT = 0.40, 0.30, 0.01, 6, 8, 500  # frozen by the main session
MIN_PX, NMIN = 100, 100  # not in the text of Rule B: same smallest size and smallest number of places as Rule A
FLOOR = 0.31             # fully changed ground at Langtang; only used to say where a drop of 0.40 is impossible


def places_b(g):
    """Mean over visible, ice-free pixels only."""
    dem = np.nan_to_num(g["dem"], nan=float(np.nanmin(g["dem"])))
    ok = g["vis"].astype(bool) & np.isfinite(g["dem"]) & (g["ice"] < .5)
    return L.Places(g["scar"], dem, ok, np.zeros(dem.shape, "f4"))


def similar(pl):
    f, r, c = pl.f, pl.rr, pl.cc
    n = f["vis"] * pl.size
    return (n[r, c] >= MIN_PX) & (np.abs(f["slope"][r, c] - f["slope"][pl.r0, pl.c0]) <= SLOPE) & (np.abs(f["h"][r, c] - f["h"][pl.r0, pl.c0]) <= HEIGHT)


def rule_b(pl, sim, now, others):
    px = float(pl.f["vis"][pl.r0, pl.c0] * pl.size)
    if px < MIN_PX:
        return dict(usable=False, why=f"only {px:.0f} visible ice-free pixels")
    if len(others) < MIN_PAIRS:
        return dict(usable=False, why=f"only {len(others)} other pairs")
    usual = np.nanmedian(np.array(others), 0)
    (us, uc), (e, ec) = pl.at(usual), pl.at(now)
    if not (np.isfinite(us) and np.isfinite(e)):
        return dict(usable=False, why="no valid coherence at the scar")
    d = (uc - ec)[sim]
    d = d[np.isfinite(d)]
    out = dict(usual=round(float(us), 3), now=round(float(e), 3), drop=round(float(us - e), 3), other_pairs=len(others), similar=len(d), room=bool(us - FLOOR >= OWN))
    if len(d) < NMIN:
        return dict(usable=False, why=f"only {len(d)} similar places", **out)
    share = float((d >= SIDE).mean())
    return dict(usable=True, **out, similar_drop30=round(share, 4), as_large=int((d >= us - e).sum()), own=bool(us - e >= OWN), hit=bool(us - e >= OWN and share < SHARE))


def run(budget):
    t0 = time.monotonic()
    R = importlib.import_module("53_rules")
    use = json.load(open(L.Q / "usable.json"))
    done = L.Q / "rows_b.json"
    old = json.load(open(done)) if done.exists() else {}
    res, ordi = [], []
    for k in R.cases:
        for r in R.tracks(k):
            u = use.get(k, {}).get(str(r["track"]), {})
            if not u.get("sees"):
                continue
            d, g, _ = L.load_case(k, r["track"])
            have = [p for p, v in r["pairs"].items() if (d / f"{R.tag(v)}.npz").exists()]
            y1 = R.event_year(k)
            if f"{y1}_w0" not in have:
                continue
            key = f"{k}_{r['track']}"
            if old.get(key, {}).get("n") != len(have):
                if time.monotonic() - t0 > budget:
                    print("time budget used at", key)
                    break
                pl = places_b(g)
                sim = similar(pl)
                M = {p: pl.mean(R.load(d, r["pairs"][p])) for p in have}
                rows = []
                for p in have:
                    q = rule_b(pl, sim, M[p], [M[o] for o in have if o != p])
                    rows.append(dict(case=k, tier=R.cases[k]["tier"], one_year="thin" in r, track=r["track"], dir=r["dir"], primary=u.get("primary", False), year=int(p[:4]), week=int(p[-1]), pair=R.tag(r["pairs"][p]),
                                     days_before=round(r["days_before"] + 12 * int(p[-1]), 1), **q))
                old[key] = dict(n=len(have), rows=rows)
                json.dump(old, open(done, "w"), default=float)
            for x in old[key]["rows"]:
                (res if x["year"] == y1 else ordi).append(x)
    for f, rows in (("results_b.csv", res), ("ordinary_b.csv", ordi)):
        if rows:
            ks = list(dict.fromkeys(q for x in rows for q in x))
            with open(L.Q / f, "w", newline="") as h:
                w = csv.DictWriter(h, ks)
                w.writeheader()
                w.writerows(rows)
    for x in res:
        print({q: x[q] for q in x if q not in ("dir", "year", "own")})
    q = [x for x in ordi if x.get("usable") and x["primary"]]
    print("ordinary years, primary tracks:", sum(x["hit"] for x in q), "hits in", len(q), "pairs")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(float(sys.argv[2]) if len(sys.argv) > 2 else 110)
    else:  # test on the discovery case; the table of the main session is 0.41 (T121) and 0.47 (T19)
        import glob
        import os
        for t, last in ((121, "20260807_20260819"), (19, "20260812_20260824")):
            d, g, _ = L.load_case("_test_langtang", t)
            pl = places_b(g)
            sim = similar(pl)
            F = {}
            for f in sorted(glob.glob(f"{d}/2*.npz")):
                p = os.path.basename(f)[:17]
                a, b = (np.datetime64(f"{x[:4]}-{x[4:6]}-{x[6:]}") for x in p.split("_"))
                if (b - a).astype(int) == 12 and p[4:8] >= "0701" and p[13:] <= "0831":
                    F[p] = pl.mean(np.load(f)["c"] / 250.0)
            for p in F:
                q = rule_b(pl, sim, F[p], [v for o, v in F.items() if o != p])
                print(t, p, {x: q[x] for x in q if x not in ("own",)}, "<- last pair" if p == last else "")
