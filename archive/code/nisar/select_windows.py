"""Choose the holdout windows by the rule in H01_holdout.md. Reads outlines, coarse terrain and catalogue metadata only, never a NISAR image."""
import json
import os
import sys
import time

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.windows import from_bounds

from win import ENV, W, cmr_products, net_slot, save_json

T0, BUDGET = time.time(), float(sys.argv[1])
BOX = {"Himalaya": (76, 27, 96, 35), "Karakoram": (74, 34.5, 78, 37), "Pamir": (70, 37, 76, 40), "Alps": (6, 45, 14, 47.7),
       "Alaska": (-155, 58, -136, 63.5), "Andes": (-78, -36, -65, -8)}
REG = {"14_south_asia_west": ("Himalaya", "Karakoram"), "15_south_asia_east": ("Himalaya",), "13_central_asia": ("Pamir", "Himalaya", "Karakoram"),
       "11_central_europe": ("Alps",), "01_alaska": ("Alaska",), "16_low_latitudes": ("Andes",), "17_southern_andes": ("Andes",)}
SCAR = (85.5255, 28.2885)
gp = f"{W}/rgi_all.gpkg"


def km(a, b):
    la = np.radians((a[1] + b[1]) / 2)
    return 111.2 * np.hypot((a[0] - b[0]) * np.cos(la), a[1] - b[1])


def build_rgi():
    parts = []
    for r in REG:
        f = f"{W}/rgi_{r}.gpkg"
        if not os.path.exists(f):
            if time.time() - T0 > BUDGET:
                print("budget used while fetching outlines")
                sys.exit()
            u = f"https://cluster.klima.uni-bremen.de/~fmaussion/misc/rgi7_data/l5_rgi7b1_zip/RGI2000-v7.0-G-{r}.zip"
            with net_slot():
                q = requests.get(u, timeout=120)
            q.raise_for_status()
            z = f"{W}/_{r}.zip"
            open(z, "wb").write(q.content)
            g = gpd.read_file(f"zip://{z}")
            keep = np.zeros(len(g), bool)
            for b in REG[r]:
                x0, y0, x1, y1 = BOX[b]
                keep |= g.cenlon.between(x0 - 1, x1 + 1) & g.cenlat.between(y0 - 1, y1 + 1)
            g = g[keep][["rgi_id", "cenlon", "cenlat", "area_km2", "slope_deg", "geometry"]]
            g.to_file(f + ".tmp.gpkg", driver="GPKG")
            os.replace(f + ".tmp.gpkg", f)
            os.remove(z)
            print(r, len(q.content) // 10 ** 6, "MB,", len(g), "outlines kept", flush=True)
        parts.append(f)
    if not os.path.exists(gp):
        a = pd.concat([gpd.read_file(f) for f in parts]).drop_duplicates("rgi_id")
        a.to_file(gp + ".tmp.gpkg", driver="GPKG")
        os.replace(gp + ".tmp.gpkg", gp)
        print("all outlines", len(a), flush=True)


def best_stack(lon, lat):
    """Track and frame with most eligible pairs; earliest public PR version of each pair."""
    g = [q for q in cmr_products(lon, lat) if q["ver"] == "PR" and q["d1"] >= "20260617" and q["pub"] <= "2026-12-24"]
    by = {}
    for q in g:
        if q["type"] != "GUNW":
            continue
        k = (q["track"], q["dirn"], q["frame"])
        p = by.setdefault(k, {})
        if (q["d1"], q["d2"]) not in p or q["pub"] < p[q["d1"], q["d2"]]["pub"]:
            p[q["d1"], q["d2"]] = q
    if not by:
        return None, 0
    k = min(by, key=lambda k: (-len(by[k]), int(k[0]), k[2]))
    pr = [by[k][d] for d in sorted(by[k], key=lambda d: (d[1], d[0]))][:12]
    go = {}
    for q in g:
        if q["type"] == "GOFF" and (q["track"], q["dirn"], q["frame"]) == k:
            if (q["d1"], q["d2"]) not in go or q["pub"] < go[q["d1"], q["d2"]]["pub"]:
                go[q["d1"], q["d2"]] = q
    for q in pr:
        o = go.get((q["d1"], q["d2"]))
        q["goff"], q["goff_pub"] = (o["h5"], o["pub"]) if o else (None, None)
    return dict(track=k[0], dirn=k[1], frame=k[2], pairs=pr), len(by[k])


def steep_share(lon, lat):
    d = 10 / 111.2
    w = d / np.cos(np.radians(lat))
    la, lo = int(np.floor(lat)), int(np.floor(lon))
    if not (la <= lat - d and lat + d <= la + 1 and lo <= lon - w and lon + w <= lo + 1):
        return None  # keep the 20 km box inside one DEM tile
    nm = f"Copernicus_DSM_COG_30_{'N' if la >= 0 else 'S'}{abs(la):02d}_00_{'E' if lo >= 0 else 'W'}{abs(lo):03d}_00_DEM"
    try:
        with net_slot(), rasterio.Env(**ENV), rasterio.open(f"https://copernicus-dem-90m.s3.amazonaws.com/{nm}/{nm}.tif") as s:
            a = s.read(1, window=from_bounds(lon - w, lat - d, lon + w, lat + d, s.transform)).astype("f4")
            ry, rx = s.res[1] * 111200, s.res[0] * 111200 * np.cos(np.radians(lat))
    except rasterio.errors.RasterioIOError:
        return None
    gy, gx = np.gradient(a, ry, rx)
    return float((np.degrees(np.arctan(np.hypot(gx, gy))) >= 25).mean())


build_rgi()
R = gpd.read_file(gp, ignore_geometry=True)
fn = f"{W}/windows.json"
st = json.load(open(fn)) if os.path.exists(fn) else dict(windows=[], done=[], log=[])
rng_master = np.random.default_rng(20261224)
seeds = {b: rng_master.integers(0, 2 ** 31, 2) for b in BOX}  # one stream per box and kind, so restarts repeat the same draws
for b, (x0, y0, x1, y1) in BOX.items():
    have = [w for w in st["windows"] if w["region"] == b]
    if b + "_ice" not in st["done"]:
        g = R[R.cenlon.between(x0, x1) & R.cenlat.between(y0, y1) & R.area_km2.between(2, 50) & (R.slope_deg >= 20)]
        g = g.sort_values("rgi_id").iloc[np.random.default_rng(seeds[b][0]).permutation(len(g))]
        tried = 0
        for _, q in g.iterrows():
            p = (float(q.cenlon), float(q.cenlat))
            ice = [w for w in st["windows"] if w["region"] == b and w["kind"] == "ice"]
            if len(ice) == 2 or tried >= 40:
                break
            if km(p, SCAR) < 100 or any(km(p, (w["lon"], w["lat"])) < 100 for w in ice):
                continue
            tried += 1
            s, n = best_stack(*p)
            st["log"].append(f"{b} ice {q.rgi_id} {p[0]:.3f} {p[1]:.3f} pairs {n}")
            if n >= 8:
                st["windows"].append(dict(id=f"{b}_ice{len(ice) + 1}", region=b, kind="ice", lon=p[0], lat=p[1], rgi_id=q.rgi_id, n_available=n, **s))
                print(st["windows"][-1]["id"], p, "track", s["track"], s["dirn"], "frame", s["frame"], "pairs", n, flush=True)
            save_json(fn, st)
            if time.time() - T0 > BUDGET:
                print("budget used")
                sys.exit()
        st["done"].append(b + "_ice")
        save_json(fn, st)
    if b + "_dry" not in st["done"]:
        r = np.random.default_rng(seeds[b][1])
        pts = np.stack([r.uniform(x0, x1, 400), r.uniform(y0, y1, 400)], 1)
        nn = st.setdefault("dry_i", {}).get(b, 0)
        ok = False
        for i in range(nn, 400):
            p = (float(pts[i, 0]), float(pts[i, 1]))
            st["dry_i"][b] = i + 1
            near = R[(abs(R.cenlat - p[1]) < 0.5) & (abs(R.cenlon - p[0]) < 1)]
            if km(p, SCAR) < 100 or (len(near) and km((near.cenlon.values, near.cenlat.values), p).min() < 25):
                continue
            s_ = steep_share(*p)
            if s_ is None or s_ < 0.35:
                continue
            s, n = best_stack(*p)
            st["log"].append(f"{b} dry draw {i} {p[0]:.3f} {p[1]:.3f} steep {s_:.2f} pairs {n}")
            if n >= 8:
                st["windows"].append(dict(id=f"{b}_dry", region=b, kind="dry", lon=p[0], lat=p[1], steep=s_, n_available=n, **s))
                print(st["windows"][-1]["id"], p, f"steep {s_:.2f}", "track", s["track"], s["dirn"], "frame", s["frame"], "pairs", n, flush=True)
                ok = True
                break
            if time.time() - T0 > BUDGET:
                save_json(fn, st)
                print("budget used")
                sys.exit()
        if not ok:
            print(b, "no dry window in 400 draws")
        st["done"].append(b + "_dry")
        save_json(fn, st)
if "events" not in st["done"]:
    for i, lon, lat, t in (("Event_Chamar", 84.9345, 28.5336, "2026-10-10T22:37:40Z"), ("Event_Lete", 83.6122, 28.6311, "2026-09-27T00:00:00Z"),
                           ("Event_Wanlixi", 121.2724, 23.7886, "2026-06-21T00:00:00Z")):
        prods = [q for q in cmr_products(lon, lat, "2025-10-01") if q["type"] == "GUNW" and q["ver"] == "PR"]
        ks = sorted({(q["track"], q["dirn"], q["frame"]) for q in prods})
        for k in ks:
            by, go = {}, {}
            for q in prods:
                if (q["track"], q["dirn"], q["frame"]) == k and q["d2"] <= t[:10].replace("-", ""):
                    if (q["d1"], q["d2"]) not in by or q["pub"] < by[q["d1"], q["d2"]]["pub"]:
                        by[q["d1"], q["d2"]] = q
            for q in cmr_products(lon, lat, "2025-10-01") if by else []:
                if q["type"] == "GOFF" and q["ver"] == "PR" and (q["track"], q["dirn"], q["frame"]) == k and (q["d1"], q["d2"]) in by:
                    if (q["d1"], q["d2"]) not in go or q["pub"] < go[q["d1"], q["d2"]]["pub"]:
                        go[q["d1"], q["d2"]] = q
            pr = [by[d] for d in sorted(by, key=lambda d: d[1])][-12:]
            for q in pr:
                o = go.get((q["d1"], q["d2"]))
                q["goff"], q["goff_pub"] = (o["h5"], o["pub"]) if o else (None, None)
            print(i, k, "pairs before failure:", len(by), [f"{q['d1']}-{q['d2']} pub {q['pub'][:10]}" for q in pr[-3:]], flush=True)
            if pr:
                st["windows"].append(dict(id=f"{i}_{k[0]}{k[1]}", region="Event", kind="event", lon=lon, lat=lat, failure=t, track=k[0], dirn=k[1], frame=k[2], n_available=len(by), pairs=pr))
    st["done"].append("events")
    save_json(fn, st)
print("windows", len(st["windows"]), "complete" if len(st["done"]) == 13 else st["done"])
