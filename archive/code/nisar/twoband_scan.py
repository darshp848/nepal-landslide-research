"""Two-band range-change scan of the 40 km window. Band A phase comes from the GUNW 20 m wrapped interferogram, band B from GSLC.
Thresholds are in notes/nisar.md (19:42 entry), set before this ran; scatter is measured with the 5 km disc around the scar blanked."""
import csv
import glob
import json
import os

import numpy as np
from pyproj import Transformer
from scipy import ndimage as ndi

import lib
import rule

LL = Transformer.from_crs(32645, 4326, always_xy=True)
ring = rule.ring_offsets(500, 1500)
bx = lambda a, w: ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w)
rows, summ = [], []
for d1, d2 in (("20260702", "20260714"), ("20260714", "20260726"), ("20260726", "20260819")):
    fb = [f"{lib.D}/gslcb40/098_{d}.npz" for d in (d1, d2)]
    if not all(os.path.exists(f) for f in fb):
        print("missing", d1, d2)
        continue
    p = lib.pairs("098")
    p = [q for q in p if q["d1"] == d1 and q["d2"] == d2][-1]
    o = lib.load(p, wrapped=True)
    T = rule.terrain("098", p["file"])
    z1, z2 = np.load(fb[0]), np.load(fb[1])
    xb, yb = z1["x"], z1["y"]
    K = 299792458.0 / (4 * np.pi * (float(z1["fB"]) - float(z1["fA"]))) * 100
    w = np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4)).astype("c8")
    w = bx(w, 3)
    ci = np.clip(np.round((xb - o["x20"][0]) / 20).astype(int), 0, len(o["x20"]) - 1)
    ri = np.clip(np.round((o["y20"][0] - yb) / 20).astype(int), 0, len(o["y20"]) - 1)
    pa = w[np.ix_(ri, ci)]
    pa = pa / (np.abs(pa) + 1e-12)
    b1, b2 = np.nan_to_num(z1["HH"]), np.nan_to_num(z2["HH"])
    D = b1 * np.conj(b2) * np.conj(pa)
    W = (41, 5)
    S = bx(D, W)
    c = np.abs(S) / np.sqrt(ndi.uniform_filter(np.abs(b1) ** 2, W) * ndi.uniform_filter(np.abs(b2) ** 2, W) + 1e-20)
    # to the 80 m grid
    cc = np.clip(np.round((o["x80"] - xb[0]) / 40).astype(int), 0, len(xb) - 1)
    rr = np.clip(np.round((yb[0] - o["y80"]) / 5).astype(int), 0, len(yb) - 1)
    S8, c8 = S[np.ix_(rr, cc)], c[np.ix_(rr, cc)]
    ok = (c8 >= 0.40) & (T["lay"] < .5) & (T["sha"] < .5)
    bias = np.angle((S8[ok] / np.abs(S8[ok])).mean())
    v = np.where(ok, np.angle(S8 * np.exp(-1j * bias)) * K, np.nan)
    a = v - rule.ring_median(v, ring, 0.25)
    X, Y = np.meshgrid(o["x80"], o["y80"])
    blind = np.hypot(X - lib.SX, Y - lib.SY) < lib.BLIND_R
    q = np.isfinite(a) & ~T["rgi"] & ~blind
    s = 1.4826 * np.median(np.abs(a[q]))
    src = lib.source_mask(o["x80"], o["y80"])
    line = f"{d1}-{d2} usable slopes {ok[T['slope'] >= 25].mean():.2f}, scar usable {ok[src].mean():.2f}, scatter {s:.1f} cm, scar median {np.nanmedian(a[src & np.isfinite(a)]):+.1f} cm |"
    for thr in (max(20.0, 4 * s), 30.0, 40.0, 50.0):
        cl, lab = rule.clusters(a, T, thr, dict(rule.PAR, amin_km2=0.05))
        cl.sort(key=lambda k: -k["score"])
        non = [k for k in cl if not k["is_glacier"]]
        hit = [k for k in cl if ((lab == k["id"]) & src).sum() * rule.KM2 >= 0.04]
        line += f" T={thr:.0f}: {len(cl)} clusters, {len(non)} off ice, scar rank {[(cl.index(k) + 1, non.index(k) + 1 if k in non else 'ice') for k in hit] or '-'};"
        summ.append(dict(d1=d1, d2=d2, thr=thr, n=len(cl), n_non=len(non), scar=[(cl.index(k) + 1, non.index(k) + 1 if k in non else None) for k in hit], scatter=float(s)))
        if thr == max(20.0, 4 * s):
            for i, k in enumerate(cl):
                m = lab == k["id"]
                lon, lat = LL.transform(o["x80"][int(round(k["col"]))], o["y80"][int(round(k["row"]))])
                rows.append(dict(d1=d1, d2=d2, threshold_cm=round(thr, 1), rank_all=i + 1, rank_nonglacier=non.index(k) + 1 if k in non else "", mean_cm=round(k["mean_cm12"] * k["sign"], 1),
                                 area_km2=round(k["area_km2"], 3), slope=round(k["slope"], 1), elev=round(k["elev"]), glacier_frac=round(k["glacier_frac"], 2),
                                 coh=round(float(np.median(c8[m])), 2), lon=round(lon, 5), lat=round(lat, 5), is_source=k in hit))
    print(line, flush=True)
    np.savez_compressed(f"{lib.D}/twoband_{d1}_{d2}.npz", a=a.astype("f4"), coh=c8.astype("f4"), ok=ok)
fn = f"{lib.D}/flagged_twoband.csv"
with open(fn + ".part", "w", newline="") as fo:
    w = csv.DictWriter(fo, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
os.replace(fn + ".part", fn)
json.dump(summ, open(f"{lib.D}/twoband_summary.json", "w"), indent=1, default=float)
