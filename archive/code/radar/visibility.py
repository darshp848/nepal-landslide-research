"""Run the geometry for every track, save the masks as COGs and tabulate what is seen by 0, 1, 2+ geometries."""
import json
import sys

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.shutil import copy as rcopy

import geometry as G

D = G.D
BOX = (255000, 3080000, 455000, 3180000)
NAMED = ["S1_85A", "S1_12A", "S1_19D", "S1_121D"]


def cog(path, arr, T, nodata, desc=None):
    arr = arr if arr.ndim == 3 else arr[None]
    tmp = path + ".tmp.tif"
    with rasterio.open(tmp, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=arr.shape[0], dtype=arr.dtype,
                       crs="EPSG:32645", transform=T, nodata=nodata, compress="deflate", tiled=True) as d:
        d.write(arr)
        if desc:
            for i, s in enumerate(desc):
                d.set_band_description(i + 1, s)
    rcopy(tmp, path, driver="COG", compress="deflate", overview_resampling="nearest")
    import os
    os.remove(tmp)


def compute():
    with rasterio.open(D + "dem30.tif") as s:
        z, T = s.read(1), s.transform
    gs = G.geoms()
    c0, r0 = int((BOX[0] - T.c) / 30), int((T.f - BOX[3]) / 30)
    w, h = (BOX[2] - BOX[0]) // 30, (BOX[3] - BOX[1]) // 30
    sl = np.s_[r0:r0 + h, c0:c0 + w]
    Tb = rasterio.transform.from_origin(T.c + c0 * 30, T.f - r0 * 30, 30, 30)
    dx, dy = G.terrain(z, 30)
    slope = np.degrees(np.arctan(np.hypot(dx, dy)))[sl].astype("float32")
    asp = (np.degrees(np.arctan2(-dx, -dy)) % 360)[sl].astype("float32")
    zz = z[sl]
    np.savez_compressed(D + "terrain_box.npz", z=zz.astype("float32"), slope=slope, aspect=asp, T=np.array(Tb)[:6])
    code, sens, names = [], [], []
    for k, g in gs.items():
        m = G.run(g, z, T)
        img, w3 = G.well(m)
        _, w5 = G.well(m, 0.5)
        # 0 outside swath, 1 shadow, 2 layover, 3 imaged but poor, 4 well seen (|C|>=0.3), 5 well seen (|C|>=0.5)
        c = np.where(~m["inside"], 0, np.where(m["shadow"], 1, np.where(m["layover"], 2, np.where(w5, 5, np.where(w3, 4, 3))))).astype("uint8")
        code.append(c[sl])
        sens.append(np.clip(np.rint(np.nan_to_num(m["sens"][sl]) * 100), -100, 100).astype("int8"))
        names.append(k)
        cc = c[sl][m["inside"][sl]]
        print(k, "in swath %.0f%%" % (100 * m["inside"][sl].mean()), "shadow %.1f layover %.1f" % (100 * (cc == 1).mean(), 100 * (cc == 2).mean()), flush=True)
    cog(D + "visibility_class.tif", np.stack(code), Tb, 255, names)
    cog(D + "downslope_sensitivity_x100.tif", np.stack(sens), Tb, -128, names)


def load():
    with rasterio.open(D + "visibility_class.tif") as s:
        return s.read(), list(s.descriptions), s.transform


def counts(code, names, sel, lev):
    ix = [i for i, n in enumerate(names) if n in sel]
    return (code[ix] >= lev).sum(0)


def table():
    code, names, T = load()
    t = np.load(D + "terrain_box.npz")
    dom = (t["slope"] > 30) & (t["z"] > 4000)
    src = gpd.read_file("./data/source.geojson").to_crs(32645)
    sm = geometry_mask(src.geometry, code.shape[1:], T, invert=True)
    s1all = [n for n in names if n.startswith("S1")]
    ni = [n for n in names if n.startswith("NI")]
    sets = {"S1 (4 named)": NAMED, "S1 (+158A)": s1all, "NISAR": ni, "S1 named + NISAR": NAMED + ni, "all": s1all + ni}
    A = t["aspect"]
    res = {}

    def pr(tag, m):
        for nm, sel in sets.items():
            row = []
            for lev in (3, 4, 5):
                n = counts(code, names, sel, lev)[m]
                row.append([100 * (n == 0).mean(), 100 * (n == 1).mean(), 100 * (n >= 2).mean()])
            res[tag + "|" + nm] = row
            print(f"{tag:14s} {nm:18s}" + "  ".join("%5.1f/%5.1f/%5.1f" % tuple(r) for r in row))

    print("columns: 0/1/2+ geometries [%] for imaged | well seen (0.3) | well seen (0.5)")
    print("domain km2 (map area)", dom.sum() * 9e-4, "source px", sm.sum())
    pr("domain", dom)
    pr("source", sm)
    print("source steep part")
    pr("source>30", sm & (t["slope"] > 30))
    for i, a in enumerate(["N", "NE", "E", "SE", "S", "SW", "W", "NW"]):
        m = dom & (np.abs((A - i * 45 + 180) % 360 - 180) <= 22.5)
        print(a, "share of domain %.1f%%" % (100 * m.sum() / dom.sum()))
        pr(a, m)
    print("\nper track over the domain inside its swath: shadow layover poor well0.3 well0.5; then source: same")
    for i, n in enumerate(names):
        c = code[i][dom]
        c = c[c > 0]
        s = code[i][sm]
        f = lambda v: " ".join("%5.1f" % (100 * np.mean(x)) for x in (v == 1, v == 2, v == 3, v >= 4, v >= 5))
        print(f"{n:9s} swath {100 * len(c) / dom.sum():5.1f}% |", f(c), "| source", "outside" if (s == 0).all() else f(s))
        res["track|" + n] = [len(c) / dom.sum()] + [float(np.mean(x)) for x in (c == 1, c == 2, c == 3, c >= 4, c >= 5)]
    # aspect x slope for the common case: where all four look directions exist
    json.dump(res, open(D + "visibility_table.json", "w"), indent=0, default=float)


if __name__ == "__main__":
    globals()[sys.argv[1]]()
