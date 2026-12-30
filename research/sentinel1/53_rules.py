"""Registered coherence test: decide usability from earlier years only, then run the rules.
53_rules.py usable [seconds]   -> coh/usable.json (reads earlier-year products only)
53_rules.py run [seconds]      -> coh/results_a.csv, coh/ordinary_a.csv (Rule A)"""
import csv
import json
import sys
import time
import warnings

import numpy as np

import coh_lib as L

warnings.filterwarnings("ignore", category=RuntimeWarning)
C = L.Q
cases, plan = (json.load(open(C / f"{f}.json")) for f in ("cases", "plan"))


def tag(v):
    return f"{v[0].split('_')[3][:8]}_{v[1].split('_')[3][:8]}"


def load(d, v):
    f = d / f"{tag(v)}.npz"
    return np.load(f)["c"] / 250.0 if f.exists() else None


def setup(k, r, keep=lambda p: True):
    d, g, m = L.load_case(k, r["track"])
    pl = L.Places(g["scar"], np.nan_to_num(g["dem"], nan=float(np.nanmin(g["dem"]))), g["vis"] & np.isfinite(g["dem"]), g["ice"])
    maps = {}
    for p, v in r["pairs"].items():
        if keep(p):
            c = load(d, v)
            if c is not None:
                maps[p] = pl.mean(c)
    return pl, maps, m


def event_year(k):
    return int(cases[k]["failure_utc"][:4])


def tracks(k):
    return [r for r in plan[k] if "why" not in r and (C / k / f"T{r['track']:03d}" / "meta.json").exists()]


def usable():
    f = C / "usable.json"
    out = json.load(open(f)) if f.exists() else {}
    for k in cases:
        o = out.setdefault(k, {})
        for r in tracks(k):
            t = str(r["track"])
            d = C / k / f"T{r['track']:03d}"
            m = json.load(open(d / "meta.json"))
            o.setdefault(t, {})
            sees = m["scar_visible"] >= L.MIN_VIS and m["scar_px"] * m["scar_visible"] >= L.MIN_PX
            u = dict(sees=bool(sees), one_year="thin" in r, visible=round(m["scar_visible"], 2), scar_px=m["scar_px"], days_before=r["days_before"], incidence=round(90 - m["elev_angle_deg"]), dir=r["dir"])
            if not sees:
                u["why"] = "scar not seen (layover, shadow or too few pixels)"
            else:
                ys = [y for y in r["years"] if (d / f"{tag(r['pairs'][f'{y}_w0'])}.npz").exists()]
                u["years_read"] = ys
                if o[t].get("years_read") == ys and "usual" in o[t]:
                    u.update({q: o[t][q] for q in ("usual", "matched", "usable", "why") if q in o[t]})
                elif ys:
                    if time.monotonic() - T0 > BUDGET:
                        print("time budget used at", k, t)
                        json.dump(out, open(f, "w"), indent=1)
                        return
                    pl, maps, _ = setup(k, r, lambda p: p.endswith("_w0") and int(p[:4]) != event_year(k))
                    us = np.nanmedian(np.array(list(maps.values())), 0)
                    u["usual"] = round(float(us[pl.r0, pl.c0]), 3)
                    u["by_year"] = {p[:4]: round(float(v[pl.r0, pl.c0]), 2) for p, v in sorted(maps.items())}
                    for lim in L.LADDER:
                        u["matched"] = int((pl.matched(us, lim) & np.isfinite(pl.at(us)[1])).sum())
                        if u["matched"] >= L.NMIN:
                            break
                    bad = "coherence missing" if not np.isfinite(u["usual"]) else f"usual coherence {u['usual']:.2f}, no room to drop" if u["usual"] < L.MIN_USUAL else \
                        f"only {u['matched']} similar places" if u["matched"] < L.NMIN else None if len(ys) >= (1 if "thin" in r else L.MIN_YEARS) else "fewer than 2 earlier years read"
                    u["one_year"] = "thin" in r
                    u["usable"] = bad is None
                    if bad:  # decided from earlier years only
                        u["why"] = bad
            o[t] = u
        ok = sorted((u["days_before"], t) for t, u in o.items() if u.get("usable"))
        for t, u in o.items():
            u["primary"] = bool(ok and ok[0][1] == t)
        print(k, {t: {q: u[q] for q in ("dir", "days_before", "visible", "usual", "by_year", "matched", "usable", "primary", "why") if q in u} for t, u in o.items()}, flush=True)
    json.dump(out, open(f, "w"), indent=1)


def run():
    use = json.load(open(C / "usable.json"))
    res, ordi = [], []
    done = C / "rows_a.json"
    old = json.load(open(done)) if done.exists() else {}
    for k in cases:
        for r in tracks(k):
            u = use.get(k, {}).get(str(r["track"]), {})
            if not u.get("usable"):
                continue
            key = f"{k}_{r['track']}"
            n = sum((C / k / f"T{r['track']:03d}" / f"{tag(v)}.npz").exists() for v in r["pairs"].values())
            if old.get(key, {}).get("n") != n:
                if time.monotonic() - T0 > BUDGET:
                    print("time budget used at", key)
                    break
                pl, maps, m = setup(k, r)
                y1 = event_year(k)
                a, b = [], []
                for w in range(4):
                    for y in [y1] + r["years"]:
                        if f"{y}_w{w}" not in maps:
                            continue
                        oth = [maps[f"{q}_w{w}"] for q in r["years"] if q != y and f"{q}_w{w}" in maps]
                        q = L.rule_a(pl, maps[f"{y}_w{w}"], oth, 1 if "thin" in r else L.MIN_YEARS)
                        row = dict(case=k, tier=cases[k]["tier"], one_year="thin" in r, track=r["track"], dir=r["dir"], primary=u["primary"], year=y, week=w, pair=tag(r["pairs"][f"{y}_w{w}"]), days_before=round(r["days_before"] + 12 * w, 1), **q)
                        if y == y1 and w == 0 and q.get("usable"):
                            ps = []
                            for dr, dc in ((-5, 0), (5, 0), (0, -5), (0, 5), (-5, 5), (5, 5), (5, -5), (-5, -5)):
                                keep = pl.r0, pl.c0
                                pl.r0, pl.c0 = keep[0] + dr, keep[1] + dc
                                ps.append(L.rule_a(pl, maps[f"{y}_w0"], oth, 1 if "thin" in r else L.MIN_YEARS).get("p", np.nan))
                                pl.r0, pl.c0 = keep
                            row["p_if_moved_100m"] = f"{np.nanmin(ps):.3f}-{np.nanmax(ps):.3f}"
                        (a if y == y1 else b).append(row)
                old[key] = dict(n=n, a=a, b=b)
                json.dump(old, open(done, "w"), default=float)
            res += old[key]["a"]
            ordi += old[key]["b"]
    for f, rows in (("results_a.csv", res), ("ordinary_a.csv", ordi)):
        if rows:
            ks = list(dict.fromkeys(q for x in rows for q in x))
            with open(C / f, "w", newline="") as h:
                w = csv.DictWriter(h, ks)
                w.writeheader()
                w.writerows(rows)
    for x in res:
        print({q: x[q] for q in ("case", "tier", "track", "primary", "pair", "days_before", "usual", "now", "drop", "matched", "independent", "as_large", "p", "hit", "p_if_moved_100m", "why") if q in x and x[q] == x[q]})
    q = [x for x in ordi if x.get("usable") and x["primary"]]
    print("ordinary years, primary tracks:", sum(x["hit"] for x in q), "hits in", len(q), "pairs")


if __name__ == "__main__":
    T0, BUDGET = time.monotonic(), float(sys.argv[2]) if len(sys.argv) > 2 else 110
    {"usable": usable, "run": run}[sys.argv[1]]()
