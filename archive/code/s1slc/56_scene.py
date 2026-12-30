"""How often do Rules A and B fire in ordinary years, anywhere in the scene? Written and hashed before any scene number was seen.

Earlier years only (no failure-year pair is tested). Targets: copies of the scar outline every 400 m on slopes steeper than 25 deg on average, seen (as the
scar must be), with usual coherence of at least 0.45 for Rule A. The scar and everything within its own exclusion ring is left out.
Alarms closer than one outline length count as one. Area = 0.16 km2 per target. Usage: 56_scene.py [seconds] -> coh/scene.csv"""
import csv
import importlib
import json
import sys
import time
import warnings

import numpy as np

import coh_lib as L
import rule_b as B

warnings.filterwarnings("ignore", category=RuntimeWarning)
R = importlib.import_module("53_rules")
STEEP, KM2 = 25.0, 0.16


def separate(p, reach):
    todo, n = p.tolist(), 0
    while todo:
        q = todo.pop()
        todo = [x for x in todo if np.hypot(x[0] - q[0], x[1] - q[1]) > reach]
        n += 1
    return n


def rank(pl, i, usual, drop, dmin, own):
    """Rule A at target number i of the places: same matching as coh_lib.rule_a, with the target itself and its ring left out."""
    f, r, c = pl.f, pl.rr, pl.cc
    far = np.hypot(r - r[i], c - c[i]) * L.PX > L.FAR + (pl.m.shape[0] // 2) * L.PX
    da = np.abs(np.degrees(np.angle(np.exp(1j * (own["asp"] - own["asp"][i])))))
    for lim in L.LADDER:
        q = far & np.isfinite(drop) & (np.abs(own["h"] - own["h"][i]) <= lim["h"]) & (np.abs(own["slope"] - own["slope"][i]) <= lim["slope"]) & (da <= lim["asp"]) & \
            (np.abs(own["ice"] - own["ice"][i]) <= lim["ice"]) & (np.abs(own["vis"] - own["vis"][i]) <= lim["vis"]) & (np.abs(usual - usual[i]) <= lim["usual"])
        n = int(q.sum())
        if n >= L.NMIN:
            return ((drop[q] >= drop[i]).sum() + 1) / (n + 1)
    return np.nan


def case(k, r):
    d, g, _ = L.load_case(k, r["track"])
    y1 = R.event_year(k)
    pl, maps, _ = R.setup(k, r)
    grid4 = (pl.rr % (4 * L.STEP) == pl.rr[0] % (4 * L.STEP)) & (pl.cc % (4 * L.STEP) == pl.cc.min() % (4 * L.STEP))
    own = {q: v[pl.rr, pl.cc] for q, v in pl.f.items()}
    reach = pl.m.shape[0]
    seen = grid4 & (own["vis"] >= L.MIN_VIS) & (own["vis"] * pl.size >= L.MIN_PX) & (own["slope"] >= STEEP)
    rows = []
    pb = B.places_b(g)
    ob = {q: v[pb.rr, pb.cc] for q, v in pb.f.items()}
    seenb = grid4 & (ob["vis"] * pb.size >= B.MIN_PX) & (ob["slope"] >= STEEP)
    MB = {p: pb.mean(R.load(d, v))[pb.rr, pb.cc] for p, v in r["pairs"].items() if p in maps}
    for p in sorted(maps):
        y, w = int(p[:4]), int(p[-1])
        if y == y1:
            continue
        row = dict(case=k, track=r["track"], pair=R.tag(r["pairs"][p]), week=w)
        oth = [maps[f"{q}_w{w}"][pl.rr, pl.cc] for q in r["years"] if q != y and f"{q}_w{w}" in maps]
        if len(oth) >= L.MIN_YEARS:
            usual = np.nanmedian(np.array(oth), 0)
            drop = usual - maps[p][pl.rr, pl.cc]
            ok = seen & (usual >= L.MIN_USUAL) & np.isfinite(drop)
            t = np.where(ok & (drop >= L.MIN_DROP))[0]
            hit = np.array([i for i in t if rank(pl, i, usual, drop, L.MIN_DROP, own) <= L.P_HIT], int)
            row.update(a_targets=int(ok.sum()), a_hits=len(hit), a_alarms=separate(np.c_[pl.rr[hit], pl.cc[hit]], reach))
        oth = [v for q, v in MB.items() if q != p]
        if len(oth) >= B.MIN_PAIRS:
            usual = np.nanmedian(np.array(oth), 0)
            drop = usual - MB[p]
            ok = seenb & np.isfinite(drop)
            hit = []
            for i in np.where(ok & (drop >= B.OWN))[0]:
                q = (ob["vis"] * pb.size >= B.MIN_PX) & (np.abs(ob["slope"] - ob["slope"][i]) <= B.SLOPE) & (np.abs(ob["h"] - ob["h"][i]) <= B.HEIGHT) & np.isfinite(drop)
                if q.sum() >= B.NMIN and (drop[q] >= B.SIDE).mean() < B.SHARE:
                    hit.append(i)
            hit = np.array(hit, int)
            row.update(b_targets=int(ok.sum()), b_room=int((ok & (usual >= B.FLOOR + B.OWN)).sum()), b_own=int((ok & (drop >= B.OWN)).sum()), b_hits=len(hit), b_alarms=separate(np.c_[pb.rr[hit], pb.cc[hit]], reach))
        rows.append(row)
        print({q: row[q] for q in row}, flush=True)
    return rows


if __name__ == "__main__":
    t0, budget = time.monotonic(), float(sys.argv[1]) if len(sys.argv) > 1 else 110
    use = json.load(open(L.Q / "usable.json"))
    done = L.Q / "scene.json"
    old = json.load(open(done)) if done.exists() else {}
    for k in R.cases:
        for r in R.tracks(k):
            u = use.get(k, {}).get(str(r["track"]), {})
            if not (u.get("usable") and u.get("primary")) or u.get("one_year") or f"{k}_{r['track']}" in old:
                continue
            if time.monotonic() - t0 > budget:
                print("time budget used at", k)
                break
            old[f"{k}_{r['track']}"] = case(k, r)
            json.dump(old, open(done, "w"))
    rows = [x for v in old.values() for x in v]
    ks = ["case", "track", "pair", "week", "a_targets", "a_hits", "a_alarms", "b_targets", "b_room", "b_own", "b_hits", "b_alarms"]
    with open(L.Q / "scene.csv", "w", newline="") as h:
        w = csv.DictWriter(h, ks)
        w.writeheader()
        w.writerows(rows)
    for q in "ab":
        v = [x for x in rows if f"{q}_targets" in x]
        km = sum(x[f"{q}_targets"] for x in v) * KM2
        n, s = sum(x[f"{q}_alarms"] for x in v), sum(x[f"{q}_hits"] for x in v)
        if km:
            print(f"Rule {q.upper()}: {len(v)} pairs, {km:.0f} km2-pairs, {s} target hits ({s * KM2 / km:.4f} per slope and pair), {n} separate alarms, {n / km * 1000:.2f} per 1000 km2 and pair")
