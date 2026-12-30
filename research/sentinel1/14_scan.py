"""Open the source: run the frozen rule pair by pair in time order. Refuses to run unless notes/s1slc.md holds the frozen numbers.
Writes scan.csv (one row per kind, track and pair) and clusters.csv (every flagged cluster)."""
import csv

import numpy as np

import controls
import rule
from s1 import D, R

if "FROZEN phase and coherence" not in (R / "notes/s1slc.md").read_text(encoding="utf8"):
    raise SystemExit("thresholds are not frozen yet; not opening the source")
T, P = rule.terrain(), rule.PAR
src = T["src"] >= .5
YEARS = (2018, 2024, 2025)
rows, cl_rows = [], []


def have(p):
    return (D / "hyp" / f"{p}.npz").exists()


def describe(kind, year, tr, p, a, raw, thr, prev):
    """a: map the clusters are drawn from; raw: map for the source-versus-controls statistic."""
    cur = rule.clusters(a, thr)
    c = sorted(rule.persist(cur, prev), key=lambda k: -k["score"])
    rock = [k for k in c if not k["is_ice"]]
    hit = max(c, key=lambda k: k["src"], default=None)
    hit = hit if hit and hit["src"] > 0 else None
    vis = T[f"vis{tr}"] >= .5
    r = dict(kind=kind, track=tr, pair=p, year=year, days=rule.days(p), thr=round(thr, 3),
             scanned_rock_km2=round(float((np.isfinite(a) & (T["slope"] >= 25) & (T["rgi"] < .5)).sum() * rule.KM2)),
             clusters_rock=len(rock), clusters_ice=len(c) - len(rock), alarms_rock=sum(k["alarm"] for k in rock),
             alarms_ice=sum(k["alarm"] for k in c if k["is_ice"]), src_flagged=bool(hit), src_cover=round(hit["src"], 2) if hit else 0.0,
             src_alarm=bool(hit and hit["alarm"] and hit["src"] >= .25), src_rank_all=c.index(hit) + 1 if hit else "",
             src_rank_rock=rock.index(hit) + 1 if hit in rock else "", src_usable_of_visible=round(float(np.isfinite(raw)[src & vis].mean()), 2))
    for part in ("all", "rock", "ice"):
        s, con = controls.stat(raw, tr, np.nanmean, None if part == "all" else part, min_cells=10)
        con = con[np.isfinite(con)]
        ok = np.isfinite(s) and len(con) >= 20
        md = np.median(con) if len(con) else np.nan
        r.update({f"{part}_mean": round(float(s), 3), f"{part}_ctrl_median": round(float(md), 3),
                  f"{part}_ctrl_sd": round(1.4826 * float(np.median(np.abs(con - md))), 3) if len(con) else "", f"{part}_n": len(con),
                  f"{part}_p_low": round((np.sum(con <= s) + 1) / (len(con) + 1), 4) if ok else "",
                  f"{part}_p_two": round((np.sum(np.abs(con - md) >= abs(s - md)) + 1) / (len(con) + 1), 4) if ok else ""})
    rows.append(r)
    for i, k in enumerate(c):
        cl_rows.append(dict(kind=kind, track=tr, pair=p, rank=i + 1, **{q: (round(v, 3) if isinstance(v, float) else v) for q, v in k.items()}))
    return cur


for tr in (19, 121):
    norm = {y: np.nanmedian([rule.coh_anomaly(p, blind=False) for p in rule.seq(tr, y) if have(p)], 0) for y in YEARS}
    for year in (2026,) + YEARS:
        ps = [p for p in rule.seq(tr, year) if have(p)]
        prev, prevc = None, None
        base = np.nanmean([norm[y] for y in YEARS if y != year], 0)
        for p in ps:
            a, ok = rule.anomaly(p, blind=False)
            s = rule.scatter(np.where(T["dist"] > 5000, a, np.nan), T)
            prev = describe("phase", year, tr, p, a, a, max(P["floor"], P["k"] * s), prev)
            d = rule.coh_anomaly(p, blind=False) - base
            s = rule.scatter(np.where(T["dist"] > 5000, d, np.nan), T)
            prevc = describe("coh", year, tr, p, np.minimum(d, 0), d, P["k2"] * s, prevc)
        print(tr, year, len(ps), "pairs", flush=True)

for nm, rr in (("scan.csv", rows), ("clusters.csv", cl_rows)):
    with open(D / nm, "w", newline="") as f:
        w = csv.DictWriter(f, rr[0].keys())
        w.writeheader()
        w.writerows(rr)
for r in rows:
    if r["year"] == 2026:
        print({k: r[k] for k in r if k not in ("track", "year", "days")})
