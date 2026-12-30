"""Tune floor, k, Cmin (phase) and k2 (coherence) on 2018/2024/2025 with 5 km around the source blanked.
Only tracks 19 and 121 (track 85 cannot see the source). Prints alarms per 100 km2 of scanned slope per summer.
Usage: 10_tune.py phase|coh"""
import itertools
import sys
import time

import numpy as np

import rule
from s1 import D

YEARS = (2018, 2024, 2025)
TR = (19, 121)
C = D / "blind"


def have(p):
    return (D / "hyp" / f"{p}.npz").exists()


def cached(p, Cmin):
    f = C / f"{p}_{Cmin}.npy"
    if not f.exists():
        C.mkdir(exist_ok=True)
        a, _ = rule.anomaly(p, blind=True, Cmin=Cmin)
        np.save(f, a.astype("f2"))
    return np.load(f).astype("f8")


def scanned(a, T):
    return float((np.isfinite(a) & (T["slope"] >= 25) & (T["rgi"] < .5)).sum() * rule.KM2)


def tally(maps, thr):
    """maps: anomaly per pair in time order. Returns clusters per pair and persistent alarms, split rock / ice."""
    prev, n, al = None, [0, 0], [0, 0]
    for a, t in zip(maps, thr):
        cur = rule.clusters(a, t)
        for c in rule.persist(cur, prev):
            n[c["is_ice"]] += 1
            al[c["is_ice"]] += c["alarm"]
        prev = cur
    return n, al


if __name__ == "__main__":
    T, t0 = rule.terrain(), time.time()
    sets = {(tr, y): [p for p in rule.seq(tr, y) if have(p)] for tr in TR for y in YEARS}
    print({k: len(v) for k, v in sets.items()}, "expected", {k: len(rule.seq(*k)) for k in sets})
    sets = {k: v for k, v in sets.items() if len(v) >= 3}
    if sys.argv[1] == "phase":
        for cm in (0.35, 0.5):
            M = {k: [cached(p, cm) for p in v] for k, v in sets.items()}
            S = {k: [rule.scatter(a, T) for a in v] for k, v in M.items()}
            A = np.mean([np.mean([scanned(a, T) for a in v]) for v in M.values()])
            print(f"Cmin {cm}: scatter cm/12d", {k: np.round(v, 2).tolist() for k, v in S.items()}, f"mean scanned {A:.0f} km2, {time.time() - t0:.0f} s", flush=True)
            for fl, k in itertools.product((0.4, 0.6, 0.8, 1.0, 1.39, 2.0), (6, 7, 8, 10, 12) if "ext" in sys.argv else (3, 4, 5)):
                r = [tally(M[q], [max(fl, k * s) for s in S[q]]) for q in M]
                al = np.array([x[1] for x in r], float)
                n = np.array([x[0] for x in r], float)
                rate = np.mean([al[i, 0] / (np.mean([scanned(a, T) for a in M[q]]) / 100) for i, q in enumerate(M)])
                print(f"  floor {fl:.2f} k {k}: rock clusters/summer {n[:, 0].mean():.1f}, rock alarms/summer {al[:, 0].mean():.1f} "
                      f"({rate:.2f} per 100 km2), ice alarms {al[:, 1].mean():.1f}", flush=True)
    else:
        # leave-one-year-out normal: each comparison summer is judged against the other two
        M = {k: np.array([rule.coh_anomaly(p) for p in v]) for k, v in sets.items()}
        med = {k: np.nanmedian(v, 0) for k, v in M.items()}
        for k2 in (2, 2.5, 3, 3.5, 4, 5):
            tot = []
            for (tr, y), v in M.items():
                base = np.nanmean([med[tr, z] for z in YEARS if z != y and (tr, z) in med], 0)
                d = v - base
                s = [rule.scatter(a, T) for a in d]
                n, al = tally([np.minimum(a, 0) for a in d], [k2 * q for q in s])
                tot.append((n[0], al[0], al[1], al[0] / (scanned(d[0], T) / 100), np.mean(s)))
            m = np.mean(tot, 0)
            print(f"k2 {k2}: rock clusters/summer {m[0]:.1f}, rock alarms {m[1]:.1f} ({m[3]:.2f} per 100 km2), ice alarms {m[2]:.1f}, scatter {m[4]:.3f}", flush=True)
