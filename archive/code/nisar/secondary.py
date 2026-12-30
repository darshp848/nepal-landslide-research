"""Pre-declared exploratory detectors on the 40 km window.
D2: coherence hole (coherence < 0.25 where the ring median >= 0.60).  D3: GOFF offset anomaly against the 500-1500 m ring > 4 x scatter.
Same area (0.10 km2), slope (25 deg) and glacier-label tests as the phase rule. Nothing was tuned on the scar."""
import csv
import glob
import os

import numpy as np
from pyproj import Transformer
from scipy import ndimage as ndi

import lib
import rule

LL = Transformer.from_crs(32645, 4326, always_xy=True)
ring = rule.ring_offsets(500, 1500)
rows = []


def report(det, p, cl, lab, src, T, extra=""):
    hit = [c for c in cl if ((lab == c["id"]) & src).sum() * rule.KM2 >= 0.05]
    non = [c for c in cl if not c["is_glacier"]]
    o = sorted(cl, key=lambda c: -c["score"])
    on = sorted(non, key=lambda c: -c["score"])
    rk = [(o.index(c) + 1, on.index(c) + 1 if c in on else None, round(c["mean_cm12"], 1), round(c["area_km2"], 2), round(c["glacier_frac"], 2)) for c in hit]
    print(f"{det:14s} {p} clusters {len(cl):4d} on glacier {len(cl) - len(non):4d} other {len(non):4d} | source (rank all, rank non-glacier, mean, km2, RGI share): {rk or '-'} {extra}", flush=True)
    for c in cl:
        q = lab == c["id"]
        rr, cc = int(round(c["row"])), int(round(c["col"]))
        lon, lat = LL.transform(x[cc], y[rr])
        rows.append(dict(detector=det, pair=p, id=c["id"], rank_all=o.index(c) + 1, rank_nonglacier=on.index(c) + 1 if c in on else "",
                         mean_abs=round(c["mean_cm12"], 2), sign=c["sign"], area_km2=round(c["area_km2"], 3), slope=round(c["slope"], 1),
                         elev=round(c["elev"]), glacier_frac=round(c["glacier_frac"], 2), lon=round(lon, 5), lat=round(lat, 5),
                         is_source=c in hit))


best = {}
for p in lib.pairs():
    if p["d1"] >= "20260601" and p["d2"] <= "20260819":
        best[p["track"], p["d1"]] = p
for (trk, d1), p in sorted(best.items()):
    o = lib.load(p)
    T = rule.terrain(trk, p["file"])
    x, y = o["x80"], o["y80"]
    src = lib.source_mask(x, y)
    c = np.where((T["lay"] < .5) & (T["sha"] < .5), o["coherenceMagnitude"], np.nan)
    rm = rule.ring_median(c, ring, 0.25)
    hole = np.where((c < 0.25) & (rm >= 0.60), rm - c, 0.0)
    cl, lab = rule.clusters(hole, T, 0.01)
    report("D2 coherence", f"{trk} {d1}-{p['d2']}", cl, lab, src, T, f"| ring median at scar {np.nanmedian(rm[src]):.2f}")

for f in sorted(glob.glob(f"{lib.D}/goff/098_*.npz")):
    z = np.load(f)
    n = os.path.basename(f)[:-4].split("_")
    p = next(v for k, v in best.items() if k == ("098", n[1]))
    T = rule.terrain("098", p["file"])
    x, y = z["x80"], z["y80"]
    src = lib.source_mask(x, y)
    vis = (T["lay"] < .5) & (T["sha"] < .5)
    for la in ("layer1", "layer2", "layer3"):
        for comp in ("slantRangeOffset", "alongTrackOffset"):
            v = z[f"{la}_{comp}"] * 100.0
            v = np.where(vis & np.isfinite(v) & (np.abs(v) < 3000), v, np.nan)
            med = ndi.generic_filter if False else None
            a = v - rule.ring_median(v, ring, 0.25)
            off = np.isfinite(a) & ~T["rgi"]
            s = 1.4826 * np.nanmedian(np.abs(a[off]))
            cl, lab = rule.clusters(a, T, 4 * s)
            q = src & np.isfinite(a)
            report(f"D3 {la[-1]} {comp[:5]}", f"098 {n[1]}-{n[2]}", cl, lab, src, T,
                   f"| scatter {s:.0f} cm, scar median {np.nanmedian(a[q]):+.0f} cm, n {q.sum()}")
fn = f"{lib.D}/flagged_secondary.csv"
with open(fn + ".part", "w", newline="") as fo:
    w = csv.DictWriter(fo, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
os.replace(fn + ".part", fn)
