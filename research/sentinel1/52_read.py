"""Read finished products of the registered test: coherence only (uint8, coherence x 250), +-20 km round each scar; terrain, look angles, visibility, ice and
scar mask once per case and track. Prints no coherence values. Usage: 52_read.py [seconds] | 52_read.py langtang (pipeline test on the discovery case)"""
import importlib.util
import json
import os
import re
import sys
import time
import zipfile

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from shapely.geometry import box, shape

import coh_lib as L
import edl

sp = importlib.util.spec_from_file_location("h8", "./code/s1slc/08_hyp3.py")
h8 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(h8)
C = str(L.Q)
RGI = ["./data/nisar/holdout/rgi_all.gpkg", f"{C}/outlines/rgi_more.gpkg"]


def read(buf, grid, fill, out="f4"):
    with rasterio.MemoryFile(buf) as mf, mf.open() as ds:
        e = ds.crs.to_epsg()
        if grid is None:
            return e
        assert e == grid["epsg"] and abs(ds.res[0] - L.PX) < 1e-6, (e, grid["epsg"], ds.res)
        x0, y1, n = grid["x0"], grid["y1"], grid["n"]
        w = from_bounds(x0, y1 - n * L.PX, x0 + n * L.PX, y1, ds.transform).round_offsets().round_lengths()
        return ds.read(1, window=w, boundless=True, fill_value=fill).astype(out)


def make_geom(d, case, dem_b, th_b, ph_b):
    e = read(dem_b, None, 0)
    g = gpd.GeoSeries([shape(case["geometry"])], crs=4326).to_crs(e).iloc[0]
    with rasterio.MemoryFile(dem_b) as mf, mf.open() as ds:
        ox, oy = ds.transform.c, ds.transform.f
    n = int(2 * L.HALF / L.PX)
    grid = dict(epsg=e, n=n, x0=ox + round((g.centroid.x - L.HALF - ox) / L.PX) * L.PX, y1=oy + round((g.centroid.y + L.HALF - oy) / L.PX) * L.PX)
    dem = read(dem_b, grid, 0)
    th, ph = read(th_b, grid, 0), read(ph_b, grid, 0)
    ok = th != 0
    dem = np.where(ok, dem, np.nan)
    th, ph = np.where(ok, th, np.nan), np.where(ok, ph, np.nan)
    tr = from_origin(grid["x0"], grid["y1"], L.PX, L.PX)
    scar = ~geometry_mask([g], dem.shape, tr, all_touched=False)
    if case["upper"]:
        z = dem[scar]
        scar &= dem >= np.nanmax(z) - .40 * (np.nanmax(z) - np.nanmin(z))
    ice = np.zeros(dem.shape, bool)
    b = gpd.GeoSeries([box(grid["x0"], grid["y1"] - n * L.PX, grid["x0"] + n * L.PX, grid["y1"])], crs=e).to_crs(4326).total_bounds
    k = 0
    for f in RGI:
        if os.path.exists(f):
            q = gpd.read_file(f, bbox=tuple(b))
            if len(q):
                k += len(q)
                ice |= ~geometry_mask(q.to_crs(e).geometry, dem.shape, tr)
    vis = L.visible(dem, th, ph) & ok
    np.savez_compressed(d / "geom.npz", dem=dem.astype("f4"), vis=vis, ice=ice, scar=scar)
    json.dump({**grid, "elev_angle_deg": float(np.degrees(np.nanmedian(th))), "to_sat_deg_from_east": float(np.degrees(np.nanmedian(ph))), "glaciers": k,
               "scar_px": int(scar.sum()), "scar_visible": float(vis[scar].mean())}, open(d / "meta.json", "w"))
    print("   geometry", d.parent.name, d.name, "EPSG", e, "scar px", int(scar.sum()), "visible %.2f" % vis[scar].mean(), "scar height %.0f-%.0f" % (np.nanmin(dem[scar]), np.nanmax(dem[scar])),
          "ice share %.2f" % ice[scar].mean(), "glacier outlines", k, "scene covered %.2f" % ok.mean(), flush=True)


def one(url, name, targets):
    """targets: list of (case id, case dict, track)"""
    todo = [(k, c, t) for k, c, t in targets if not (L.Q / k / f"T{t:03d}" / f"{name}.npz").exists()]
    if not todo:
        return False
    h = h8.Http(url)
    z = zipfile.ZipFile(h)
    pick = {k: next(i for i in z.infolist() if i.filename.endswith(f"_{k}.tif")) for k in ("corr", "dem", "lv_theta", "lv_phi")}
    if any(not (L.Q / k / f"T{t:03d}" / "meta.json").exists() for k, c, t in todo):
        geo = [h8.member(h, pick[k]) for k in ("dem", "lv_theta", "lv_phi")]
        for k, c, t in todo:
            d = L.Q / k / f"T{t:03d}"
            d.mkdir(parents=True, exist_ok=True)
            if not (d / "meta.json").exists():
                make_geom(d, c, *geo)
    cor = h8.member(h, pick["corr"])
    for k, c, t in todo:
        d = L.Q / k / f"T{t:03d}"
        grid = json.load(open(d / "meta.json"))
        a = read(cor, grid, 0)
        a = np.where(np.isfinite(a) & (a > 0), a, 0)
        np.savez_compressed(d / f"{name}.part.npz", c=np.round(np.clip(a, 0, 1) * 250).astype("u1"))
        os.replace(d / f"{name}.part.npz", d / f"{name}.npz")
    return True


if __name__ == "__main__":
    t0 = time.monotonic()
    if sys.argv[1:] == ["langtang"]:
        import rule

        T = rule.terrain()
        m = np.kron(T["src"] >= .5, np.ones((4, 4), bool))
        from rasterio.features import shapes
        g = max((shape(s) for s, v in shapes(m.astype("u1"), mask=m, transform=from_origin(325000, 3148000, 20, 20))), key=lambda p: p.area)
        g = gpd.GeoSeries([g], crs=32645).to_crs(4326).iloc[0]
        case = dict(geometry=g.__geo_interface__, upper=False)
        js = json.load(open(L.R / "data/s1slc/jobs.json"))
        for n, v in js.items():
            t = int(n[1:4])
            md = n[9:13]
            if t in (19, 121) and "0624" < md < "0815" and "skip" not in n and n[5:9] in ("2018", "2024", "2025", "2026") and v["status"] == "SUCCEEDED":
                if time.monotonic() - t0 > 110:
                    print("time budget used")
                    break
                one(v["files"][0], n[5:], [("_test_langtang", case, t)])
        raise SystemExit
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 110
    cases, plan, js = (json.load(open(f"{C}/{f}.json")) for f in ("cases", "plan", "jobs"))
    want = {}
    for k, tr in plan.items():
        for r in tr:
            if "why" in r:
                continue
            for p, v in r["pairs"].items():
                n = f"COH_{r['burst']}_{v[0].split('_')[3][:8]}_{v[1].split('_')[3][:8]}"
                want.setdefault(n, []).append((k, cases[k], r["track"]))
    done = left = 0
    for n, v in sorted(js.items()):
        if v["status"] != "SUCCEEDED" or n not in want:
            continue
        tag = re.sub(r"^COH_.*_(\d{8}_\d{8})$", r"\1", n)
        if time.monotonic() - t0 > budget:
            left += any(not (L.Q / k / f"T{t:03d}" / f"{tag}.npz").exists() for k, c, t in want[n])
            continue
        try:
            done += one(v["files"][0], tag, want[n])
        except (MemoryError, RuntimeError, edl.requests.RequestException) as e:
            print("skipped for now", n, type(e).__name__, str(e)[:100], flush=True)
    print("read", done, "products; still to read", left)
