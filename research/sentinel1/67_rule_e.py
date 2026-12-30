"""Exploratory Rule E (amendment 2 of registered_coherence.md): scars that Rule A cannot judge. Never counted for the marks. Usage: 67_rule_e.py [seconds] -> coh/results_e.csv"""
import csv
import importlib
import json
import sys
import time
import warnings

import numpy as np

import coh_lib as L

warnings.filterwarnings("ignore", category=RuntimeWarning)
R = importlib.import_module("53_rules")
FLOOR_E, N_E, SHARE_E, DROP_E = 0.37, 20, 0.05, 0.10
LADDER = L.LADDER + (dict(h=700, slope=12, asp=181, ice=.3, vis=.4, usual=.20),)


def wanted(u):
    """seen, enough earlier years, some coherence"""
    return bool(u.get("sees") and not u.get("one_year") and len(u.get("years_read") or []) >= 2 and (u.get("usual") or 0) >= FLOOR_E)


def one(pl, now, others):
    usual = np.nanmedian(np.array(others), 0)
    (us, uc), (e, ec) = pl.at(usual), pl.at(now)
    o = dict(usual=round(float(us), 3), now=round(float(e), 3), drop=round(float(us - e), 3), years=len(others))
    d = uc - ec
    for k, lim in enumerate(LADDER):
        q = pl.matched(usual, lim) & np.isfinite(d)
        if q.sum() >= (L.NMIN if k < 2 else N_E):
            break
    o.update(step=k + 1, similar=int(q.sum()))
    if q.sum() >= N_E:
        o.update(share_as_large=round(float((d[q] >= us - e).mean()), 3), median_drop=round(float(np.median(d[q])), 3))
    return o


if __name__ == "__main__":
    t0, budget = time.monotonic(), float(sys.argv[1]) if len(sys.argv) > 1 else 110
    use = json.load(open(L.Q / "usable.json"))
    f = L.Q / "rows_e.json"
    old = json.load(open(f)) if f.exists() else {}
    for k in R.cases:
        y1 = R.event_year(k)
        for r in R.tracks(k):
            u = use.get(k, {}).get(str(r["track"]), {})
            d = L.Q / k / f"T{r['track']:03d}"
            n = sum((d / f"{R.tag(v)}.npz").exists() for v in r["pairs"].values())
            key = f"{k}_{r['track']}"
            if not wanted(u) or not (d / f"{R.tag(r['pairs'][f'{y1}_w0'])}.npz").exists() or old.get(key, {}).get("n") == n:
                continue
            if time.monotonic() - t0 > budget:
                print("time budget used at", key)
                break
            pl, M, _ = R.setup(k, r)
            rows = []
            for p in M:
                y, w = int(p[:4]), int(p[-1])
                oth = [M[f"{q}_w{w}"] for q in r["years"] if q != y and f"{q}_w{w}" in M]
                if len(oth) >= (2 if y == y1 else 1):
                    rows.append(dict(case=k, tier=R.cases[k]["tier"], track=r["track"], dir=r["dir"], rule_a_usable=u.get("usable", False), year=y, week=w, pair=R.tag(r["pairs"][p]),
                                     days_before=round(r["days_before"] + 12 * w, 1), **one(pl, M[p], oth)))
            top = max((x["drop"] for x in rows if x["year"] != y1), default=np.nan)
            for x in rows:
                rest = max((z["drop"] for z in rows if z["year"] != y1 and z is not x), default=np.nan)
                lim = top if x["year"] == y1 else rest
                x.update(largest_ordinary_drop=lim, sign=bool(x["drop"] >= DROP_E and x["drop"] > lim and x.get("share_as_large", 1) <= SHARE_E))
            old[key] = dict(n=n, rows=rows)
            json.dump(old, open(f, "w"), default=float)
    rows = [x for v in old.values() for x in v["rows"]]
    ks = list(dict.fromkeys(q for x in rows for q in x))
    with open(L.Q / "results_e.csv", "w", newline="") as h:
        w = csv.DictWriter(h, ks)
        w.writeheader()
        w.writerows(rows)
    for x in rows:
        if x["year"] == R.event_year(x["case"]):
            print({q: v for q, v in x.items() if q not in ("dir", "year")})
    q = [x for x in rows if x["year"] != R.event_year(x["case"])]
    print("ordinary pairs:", len(q), "with the sign:", sum(x["sign"] for x in q), [(x["case"], x["pair"], x["drop"]) for x in q if x["sign"]])
