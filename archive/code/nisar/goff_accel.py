"""Offset detector plus the frozen acceleration criterion: of all GOFF clusters, how many speed up, and where does the scar rank?"""
import csv
import glob
import json
import os

import numpy as np
from pyproj import Transformer

import lib
import rule

LL = Transformer.from_crs(32645, 4326, always_xy=True)
ring = rule.ring_offsets(500, 1500)
P = rule.PAR
DT = {"20260608": 12, "20260620": 12, "20260702": 12, "20260714": 12, "20260726": 24}
T = rule.terrain("098", lib.pairs("098")[0]["file"])
vis = (T["lay"] < .5) & (T["sha"] < .5)
gx, gy = T["gx"], T["gy"]
s_ = np.hypot(gx, gy) + 1e-6
dn = np.stack([-gx / s_, -gy / s_, -s_]) / np.sqrt(1 + s_ ** 2)
e = -(dn[0] * T["lx"] + dn[1] * T["ly"] + dn[2] * T["lz"])  # LOS cm per cm of downslope motion
rows, summ = [], []
for la in ("layer1", "layer2", "layer3"):
    prev = None
    for f in sorted(glob.glob(f"{lib.D}/goff/098_*.npz")):
        z = np.load(f)
        d1, d2 = os.path.basename(f).split("_")[1:3]
        x, y = z["x80"], z["y80"]
        src = lib.source_mask(x, y)
        v = z[f"{la}_slantRangeOffset"] * 100.0
        v = np.where(vis & np.isfinite(v) & (np.abs(v) < 3000), v, np.nan)
        a = v - rule.ring_median(v, ring, 0.25)
        off = np.isfinite(a) & ~T["rgi"]
        s = 1.4826 * np.nanmedian(np.abs(a[off]))
        gl = T["rgi"] & np.isfinite(a) & (np.abs(a) < 300) & (np.abs(e) > 0.3)
        sgn = np.corrcoef(a[gl], e[gl])[0, 1]
        q36 = a[:498, :498].reshape(83, 6, 83, 6).transpose(0, 2, 1, 3).reshape(83, 83, 36)
        n36 = np.isfinite(q36).sum(-1)
        g36 = T["rgi"][:498, :498].reshape(83, 6, 83, 6).mean((1, 3))
        bm = np.nanmean(np.where(np.isfinite(q36), q36, np.nan)[(n36 > 21) & (g36 < .1)], -1)
        k12 = 12.0 / DT[d1]
        se = 1.4826 * np.median(np.abs(bm - np.median(bm))) * k12
        rate = a * k12
        cl, lab = rule.clusters(a, T, 4 * s)
        n = dict(all=len(cl), ice=sum(c["is_glacier"] for c in cl), acc=0, acc_ice=0, acc_non=0)
        acc = []
        for c in cl:
            m = lab == c["id"]
            c["src"] = float((m & src).sum() * rule.KM2) >= 0.05
            if prev is not None:
                u = m & np.isfinite(prev["rate"])
                if u.sum() >= 0.5 * m.sum():
                    v0, v1 = np.nanmedian(prev["rate"][u]) * c["sign"], np.nanmedian(rate[u]) * c["sign"]
                    c["v0"], c["v1"] = float(v0), float(v1)
                    c["acc"] = bool(v1 - v0 > P["acc_se"] * np.hypot(se, prev["se"]) and v1 > P["acc_ratio"] * max(v0, 0))
                    if c["acc"]:
                        acc.append(c)
            rr, cc = int(round(c["row"])), int(round(c["col"]))
            lon, lat = LL.transform(x[cc], y[rr])
            rows.append(dict(layer=la, d1=d1, d2=d2, area_km2=round(c["area_km2"], 3), mean_cm=round(c["mean_cm12"] * c["sign"], 1), slope=round(c["slope"], 1),
                             glacier_frac=round(c["glacier_frac"], 2), v_prev=round(c.get("v0", np.nan), 1), v_now=round(c.get("v1", np.nan), 1),
                             accel=c.get("acc"), lon=round(lon, 5), lat=round(lat, 5), is_source=c["src"]))
        acc.sort(key=lambda c: -(c["v1"] - c["v0"]))
        hit = [i + 1 for i, c in enumerate(acc) if c["src"]]
        ss = src & np.isfinite(a)
        ro, ic = ss & ~T["rgi"], ss & T["rgi"]
        print(f"{la} {d1}-{d2} scatter {s:.0f} cm, block SE {se:.1f} cm/12 d, glacier sign corr {sgn:+.2f} | clusters {n['all']} (ice {n['ice']}) | speeding up {len(acc)}"
              f" (ice {sum(c['is_glacier'] for c in acc)}) scar rank by speed-up {hit or '-'} | scar rate cm/12 d: all {np.nanmedian(rate[ss]):+.1f}, "
              f"outside RGI {np.nanmedian(rate[ro]):+.1f} (n {ro.sum()}), inside RGI {np.nanmedian(rate[ic]):+.1f} (n {ic.sum()})", flush=True)
        summ.append(dict(layer=la, d1=d1, d2=d2, scatter=float(s), se=float(se), clusters=n["all"], ice=n["ice"], accel=len(acc), accel_ice=sum(c["is_glacier"] for c in acc),
                         src_accel_rank=hit, scar=float(np.nanmedian(rate[ss])), scar_rock=float(np.nanmedian(rate[ro])), scar_ice=float(np.nanmedian(rate[ic]))))
        prev = dict(rate=rate, se=se)
print("LOS per unit downslope motion on the scar:", np.round(np.percentile(e[src], [10, 50, 90]), 2))
fn = f"{lib.D}/goff_clusters.csv"
with open(fn + ".part", "w", newline="") as fo:
    w = csv.DictWriter(fo, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
os.replace(fn + ".part", fn)
json.dump(summ, open(f"{lib.D}/goff_accel.json", "w"), indent=1)
