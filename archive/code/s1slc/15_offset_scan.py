"""Offsets at the source with the frozen rule: SNR >= 4, plane + height trend from rock > 1.5 km away removed, median over the
source outline (>= 8 points) against the same median over matched control outlines in the crop. Rock and ice apart.
Also a blind cluster scan of the smoothed offset map. Writes offsets.csv. Usage: 15_offset_scan.py [track]"""
import csv
import re
import sys

import numpy as np
from scipy import ndimage as ndi

import controls
import rule
from s1 import D, R

if "FROZEN phase and coherence" not in (R / "notes/s1slc.md").read_text(encoding="utf8"):
    raise SystemExit("thresholds are not frozen yet; not opening the source")
T = rule.terrain()
MIN = 8


def clean(f):
    z = np.load(f)
    rg = np.where((z["snr"] >= 4) & np.isfinite(z["rg"]), z["rg"], np.nan).astype("f8")
    az = np.where(np.isfinite(rg), z["az"], np.nan).astype("f8")
    ref = (T["dist"] > 1500) & (T["rgi"] < .5)
    out = []
    for a in (rg, az):
        ok = np.isfinite(a) & ref & (np.abs(a - np.nanmedian(a[ref])) < 1.0)
        out.append(rule.robust_fit(a, T["h"], ok))
    return out[0], out[1], z["snr"]


def med(p):
    return np.median(p)


if __name__ == "__main__":
    rows = []
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    for f in sorted((D / "offmap").glob(f"T{want}*.npz")):
        if not re.fullmatch(r"T\d{3}_\d{8}_\d{8}", f.stem):
            continue
        tr = int(f.stem[1:4])
        rg, az, snr = clean(f)
        r = dict(pair=f.stem, track=tr, days=rule.days(f.stem))
        for part in ("all", "rock", "ice"):
            pt = None if part == "all" else part
            s, c = controls.stat(rg, tr, med, pt, min_cells=MIN)
            c = c[np.isfinite(c)]
            sa, ca = controls.stat(az, tr, med, pt, min_cells=MIN)
            ca = ca[np.isfinite(ca)]
            n, _ = controls.stat(np.where(np.isfinite(rg), 1.0, np.nan), tr, np.sum, pt, min_cells=1)
            sd = 1.4826 * np.median(np.abs(c - np.median(c))) if len(c) > 5 else np.nan
            sda = 1.4826 * np.median(np.abs(ca - np.median(ca))) if len(ca) > 5 else np.nan
            r.update({f"{part}_rg_m": round(float(s), 3), f"{part}_sd": round(float(sd), 3), f"{part}_mdl3": round(3 * float(sd), 3), f"{part}_n": 0 if np.isnan(n) else int(n),
                      f"{part}_controls": len(c), f"{part}_p": round((np.sum(np.abs(c - np.median(c)) >= abs(s - np.median(c))) + 1) / (len(c) + 1), 3) if len(c) and np.isfinite(s) else "",
                      f"{part}_az_m": round(float(sa), 2), f"{part}_az_sd": round(float(sda), 2)})
        # blind clusters: 3x3 median, |offset| > 3 x its own rock scatter
        v = np.isfinite(rg)
        g = ndi.generic_filter(np.where(v, rg, np.nan), lambda w: np.nanmedian(w) if np.isfinite(w).sum() >= 3 else np.nan, size=3)
        s0 = rule.scatter(np.where(T["dist"] > 1500, g, np.nan), T)
        c, _ = rule.clusters(g, 3 * s0)
        c.sort(key=lambda k: -k["score"])
        hit = [i for i, k in enumerate(c) if k["src"] >= .25]
        r.update(scan_thr=round(3 * s0, 3), clusters_rock=sum(not k["is_ice"] for k in c), clusters_ice=sum(k["is_ice"] for k in c),
                 src_cluster_rank=hit[0] + 1 if hit else "", src_cluster_mean=round(c[hit[0]]["mean"] * c[hit[0]]["sign"], 3) if hit else "")
        rows.append(r)
        print({k: r[k] for k in r if k not in ("track",)}, flush=True)
    fn = D / f"offsets{want}.csv"
    with open(fn, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
