"""Apply the frozen rule to every available pair in time order; score the source only at the end of each step."""
import csv
import json
import os

import numpy as np
from pyproj import Transformer

import lib
import rule

P = rule.PAR
LL = Transformer.from_crs(32645, 4326, always_xy=True)


def cat_dates():
    from remote import granules
    return {(g["track"], g["dates"][0], g["dates"][2], g["cridv"], g["ver"]): g["insert"] for g in granules()
            if g["type"] == "GUNW" and len(g["dates"]) > 2}


def block_se(a, ok, T, n=6):
    q = np.where(ok & ~T["rgi"], a, np.nan)
    H, W = (s // n * n for s in q.shape)
    b = q[:H, :W].reshape(H // n, n, W // n, n).transpose(0, 2, 1, 3).reshape(H // n, W // n, -1)
    cnt = np.isfinite(b).sum(-1)
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore")
        m = np.nanmean(b, -1)
    m = m[cnt >= n * n * 0.6]
    return 1.4826 * np.median(np.abs(m - np.median(m)))


def main():
    pub = cat_dates()
    rows, summ, prev = [], [], {}
    pp = lib.pairs()
    # one processing version per pair for the time series: the newest reprocessing; as-live P05023 versions are scored too
    for p in sorted(pp, key=lambda p: (p["track"], p["crid"][0], p["d1"], p["crid"])):
        o = lib.load(p)
        T = rule.terrain(p["track"], p["file"])
        a, ok, r = rule.anomaly(o, T)
        off = ok & ~T["rgi"]
        scat = 1.4826 * np.nanmedian(np.abs(a[off]))
        se = block_se(a, ok, T)
        thr = max(P["floor_cm"], P["k"] * scat)
        cl, lab = rule.clusters(a, T, thr)
        src = lib.source_mask(o["x80"], o["y80"], "scar")
        X, Y = np.meshgrid(o["x80"], o["y80"])
        near = np.hypot(X - lib.SX, Y - lib.SY)
        series = p["track"] + p["crid"][0]
        K = o["connectedComponents"]
        for c in cl:
            q = lab == c["id"]
            c["src_km2"] = float((q & src).sum() * rule.KM2)
            c["is_source"] = c["src_km2"] >= 0.05
            c["dist_km"] = float(near[q].min() / 1000)
            rr, cc = int(round(c["row"])), int(round(c["col"]))
            box = K[max(0, rr - 19):rr + 20, max(0, cc - 19):cc + 20]
            maj = np.bincount(box.ravel()).argmax()
            c["unwrap_risk"] = bool((K[q] != maj).mean() > 0.5 or maj == 0)
            c["coh"] = float(np.nanmedian(o["coherenceMagnitude"][q]))
            c["lon"], c["lat"] = LL.transform(o["x80"][cc], o["y80"][rr])
            pv = prev.get(series)
            c["persist"] = c["accel"] = None
            if pv is not None and pv["d2"] == p["d1"]:
                same = pv["lab"][q]
                ids = [k["id"] for k in pv["cl"] if k["sign"] == c["sign"]]
                c["persist"] = bool(np.isin(same, ids).mean() >= P["persist"])
                u = q & np.isfinite(pv["a"])
                if u.sum() >= 0.5 * q.sum():
                    v0, v1 = np.nanmean(pv["a"][u]) * c["sign"], np.nanmean(a[u]) * c["sign"]
                    c["rate_prev"], c["rate_now"] = float(v0), float(v1)
                    c["accel"] = bool(v1 - v0 > P["acc_se"] * np.hypot(se, pv["se"]) and v1 > P["acc_ratio"] * max(v0, 0))
        for nm, sel in (("rank_all", cl), ("rank_nonglacier", [c for c in cl if not c["is_glacier"]])):
            for i, c in enumerate(sorted(sel, key=lambda c: -c["score"])):
                c[nm] = i + 1
        ins = pub.get((p["track"], p["d1"], p["d2"], p["crid"], p["ver"]))
        key = dict(track=p["track"], d1=p["d1"], d2=p["d2"], crid=p["crid"], days=int(p["dt"]), published=(ins or "")[:16])
        for c in cl:
            rows.append({**key, "threshold": thr, **{k: c.get(k) for k in (
                "id", "rank_all", "rank_nonglacier", "score", "sign", "mean_cm12", "peak_cm12", "area_km2", "slope", "elev", "glacier_frac",
                "is_glacier", "coh", "unwrap_risk", "persist", "rate_prev", "rate_now", "accel", "lon", "lat", "dist_km", "src_km2", "is_source")}})
        sv = {}
        for t in (1.0, 1.5, 2.0, 3.0, 4.0):
            c2, l2 = rule.clusters(a, T, t)
            hit = [c for c in c2 if ((l2 == c["id"]) & src).sum() * rule.KM2 >= 0.05]
            sv[t] = (len(c2), sum(not c["is_glacier"] for c in c2), bool(hit))
        nong = [c for c in cl if not c["is_glacier"]]
        s = [c for c in cl if c["is_source"]]
        ss = src & ok
        summ.append({**key, "thr": thr, "scatter": scat, "se": se, "n_all": len(cl), "n_nonglacier": len(nong),
                     "n_unwrap_ok": sum(not c["unwrap_risk"] for c in nong), "n_accel": sum(bool(c["accel"]) for c in nong),
                     "n_persist": sum(bool(c["persist"]) for c in nong),
                     "src_usable": float(ss.sum() / src.sum()), "src_coh": float(np.nanmedian(o["coherenceMagnitude"][src])),
                     "src_mean": float(np.nanmean(a[ss])) if ss.any() else None,
                     "src_p95": float(np.nanpercentile(np.abs(a[ss]), 95)) if ss.any() else None,
                     "src_rank": min((c["rank_all"] for c in s), default=None),
                     "src_accel": [c["accel"] for c in s], "sens": sv})
        prev[series] = dict(d2=p["d2"], lab=lab, cl=cl, a=a, se=se)
        z = summ[-1]
        print(f"{p['track']} {p['d1']}-{p['d2']} {p['crid']} pub {key['published']} thr {thr:.2f} | clusters {len(cl)} non-glacier {len(nong)}"
              f" persist {z['n_persist']} accel {z['n_accel']} | SOURCE usable {z['src_usable']:.2f} coh {z['src_coh']:.2f} mean "
              f"{z['src_mean'] if z['src_mean'] is None else round(z['src_mean'], 2)} p95 {z['src_p95'] and round(z['src_p95'], 2)} rank {z['src_rank']} "
              f"accel {z['src_accel']} | T=1..4: {[(v[1], 'S' if v[2] else '-') for v in sv.values()]}", flush=True)
    fn = f"{lib.D}/flagged_clusters.csv"
    with open(fn + ".part", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    os.replace(fn + ".part", fn)
    lib.save_json("rule_summary.json", summ)


main()
