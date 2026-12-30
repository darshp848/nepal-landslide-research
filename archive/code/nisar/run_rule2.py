"""Version 2 of the phase rule on the Langtang window, beside version 1. Terrain arrays are the ones version 1 used, so only F1-F4 can move the
result here (F5 matters for new windows). First the 5 km disc is blanked, to show the false-cluster counts without the scar; then the full run."""
import csv
import json
import os

import numpy as np
from pyproj import Transformer

import lib
import rule
import rule2

LL = Transformer.from_crs(32645, 4326, always_xy=True)
v1 = {(q["track"], q["d1"], q["crid"]): q for q in json.load(open(f"{lib.D}/rule_summary.json"))}
rows, summ, prev = [], [], {}
for p in sorted(lib.pairs(), key=lambda p: (p["track"], p["crid"][0], p["d1"])):
    o = lib.load(p)
    T = rule.terrain(p["track"], p["file"])
    X, Y = np.meshgrid(o["x80"], o["y80"])
    near = np.hypot(X - lib.SX, Y - lib.SY) < lib.BLIND_R
    b = dict(o, unwrappedPhase=np.where(near, np.nan, o["unwrappedPhase"]), coherenceMagnitude=np.where(near, np.nan, o["coherenceMagnitude"]))
    cb = rule2.detect(b, T)[0]
    cl, lab, a, ok, thr, scat = rule2.detect(o, T)
    src = lib.source_mask(o["x80"], o["y80"])
    sr = p["track"] + p["crid"][0]
    if sr in prev and prev[sr][0] == p["d1"]:
        rule2.persistence(cl, lab, *prev[sr][1:])
    prev[sr] = (p["d2"], cl, lab)
    o1 = sorted(cl, key=lambda c: -c["score"])
    non = [c for c in o1 if not c["is_glacier"]]
    hit = []
    for i, c in enumerate(o1):
        c["src_km2"] = float(((lab == c["id"]) & src).sum() * rule2.KM2)
        c["is_source"] = c["src_km2"] >= 0.05
        lon, lat = LL.transform(o["x80"][int(round(c["col"]))], o["y80"][int(round(c["row"]))])
        rows.append(dict(track=p["track"], d1=p["d1"], d2=p["d2"], crid=p["crid"], rank_all=i + 1, rank_nonglacier=non.index(c) + 1 if c in non else "",
                         sign=c["sign"], cells=c["cells"], area_km2=round(c["area_km2"], 3), mean_cm12=round(c["mean_cm12"], 2), slope=round(c["slope"], 1), elev=round(c["elev"]),
                         glacier_frac=round(c["glacier_frac"], 2), coh=round(c["coh"], 2), unwrap_risk=c["unwrap_risk"], persist=c.get("persist"), lon=round(lon, 5), lat=round(lat, 5),
                         src_km2=round(c["src_km2"], 3), is_source=c["is_source"]))
        if c["is_source"]:
            hit.append((i + 1, c["cells"], round(c["mean_cm12"], 2), c["unwrap_risk"], c.get("persist")))
    q = v1.get((p["track"], p["d1"], p["crid"]), {})
    s = dict(track=p["track"], d1=p["d1"], d2=p["d2"], crid=p["crid"], v1_thr=q.get("thr"), v1_n=q.get("n_all"), v1_non=q.get("n_nonglacier"), v1_src=q.get("src_rank"),
             v2_thr=float(thr), v2_n=len(cl), v2_non=len(non), v2_non_ok=sum(not c["unwrap_risk"] for c in non), v2_non_blanked=sum(not c["is_glacier"] for c in cb),
             v2_persist=sum(bool(c.get("persist")) for c in non), v2_src=hit, src_usable=float(ok[src].mean()))
    summ.append(s)
    print(f"{p['track']} {p['d1']}-{p['d2']} {p['crid']} | v1 thr {q.get('thr', np.nan):.2f} clusters {q.get('n_all')} off-glacier {q.get('n_nonglacier')} scar rank {q.get('src_rank')}"
          f" | v2 thr {thr:.2f} clusters {len(cl)} off-glacier {len(non)} (not unwrap-risk {s['v2_non_ok']}, persist {s['v2_persist']}, disc blanked {s['v2_non_blanked']}) scar (rank, cells, cm/12 d, risk, persist) {hit or '-'}", flush=True)
fn = f"{lib.D}/flagged_clusters_v2.csv"
with open(fn + ".part", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
os.replace(fn + ".part", fn)
lib.save_json("rule2_summary.json", summ)
