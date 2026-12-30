"""For how much of the year is there coherence to lose? Two steps, no failure-year pair is read:
1. calibrate: HyP3 coherence of earlier-year pairs (100 m means, steep ice-free visible ground) against the open seasonal coherence map (COH12, Dec 2019 to Nov 2020) of the same season.
   T45 and T71 = seasonal value where the median HyP3 coherence reaches 0.45 (Rule A needs it) and 0.71 (Rule B needs it).
2. per scene and season: share of steep (25 deg or more), ice-free ground above T45 and T71.
Windows of the seasonal map are read once and kept as small arrays. Usage: 65_blind_year.py [seconds]"""
import csv
import importlib
import json
import math
import sys
import time
import warnings

import numpy as np
import rasterio
from pyproj import Transformer

import coh_lib as L

B = importlib.import_module("57_blind")
warnings.filterwarnings("ignore", category=RuntimeWarning)
C = L.Q
SEASON = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring", 6: "summer", 7: "summer", 8: "summer", 9: "fall", 10: "fall", 11: "fall"}


def sample(case, season, lon, lat):
    """COH12 at points; every tile that the scene touches."""
    f = case / f"season_{season}.npy"  # case: folder of the track whose grid the points come from
    if f.exists():
        return np.load(f)
    out = np.full(lon.shape, np.nan, "f4")
    for a in range(math.floor(lat.min()), math.floor(lat.max()) + 1):
        for b in range(math.floor(lon.min()), math.floor(lon.max()) + 1):
            q = (np.floor(lat) == a) & (np.floor(lon) == b)
            for pol in ("vv", "hh"):
                try:
                    t = B.tile(a + 1, b)
                    with B.net_slot(), rasterio.Env(**B.ENV), rasterio.open(f"{B.BASE}/{t}/{t}_{season}_{pol}_COH12.tif") as s:
                        r, c = rasterio.transform.rowcol(s.transform, lon[q], lat[q])
                        r, c = np.clip(np.array(r, int), 0, s.height - 1), np.clip(np.array(c, int), 0, s.width - 1)
                        w = rasterio.windows.Window(c.min(), r.min(), c.max() - c.min() + 1, r.max() - r.min() + 1)
                        z = s.read(1, window=w)
                        v = z[r - r.min(), c - c.min()].astype("f4")
                    out[q] = np.where(v > 0, v / 100, np.nan)
                    break
                except rasterio.errors.RasterioIOError:
                    continue
    if np.isfinite(out).any():  # an all-empty answer means the network failed, not that the ground has no value
        np.save(f, out)
    return out


if __name__ == "__main__":
    t0, budget = time.monotonic(), float(sys.argv[1]) if len(sys.argv) > 1 else 110
    cases = {**json.load(open(C / "cases.json")), "_test_langtang": dict(failure_utc="2026-08-26T02:52")}
    X, Y, rows, ready = [], [], [], True
    for k, c in cases.items():
        ds = sorted((C / k).glob("T*/meta.json"), key=lambda p: -json.load(open(p))["scar_visible"])
        if not ds:
            continue
        d = ds[0].parent
        m, g = json.load(open(d / "meta.json")), np.load(d / "geom.npz")
        dem = g["dem"]
        slope, _ = L.terrain(np.nan_to_num(dem, nan=float(np.nanmin(dem))))
        i = np.arange(2, m["n"] - 2, 5)
        r, cc = np.meshgrid(i, i, indexing="ij")
        ok = np.isfinite(dem[r, cc]) & (slope[r, cc] >= 25) & ~g["ice"][r, cc].astype(bool)
        r, cc = r[ok], cc[ok]
        lon, lat = Transformer.from_crs(m["epsg"], 4326, always_xy=True).transform(m["x0"] + (cc + .5) * L.PX, m["y1"] - (r + .5) * L.PX)
        lon, lat = np.array(lon), np.array(lat)
        S = {}
        for s in B.SEASONS:
            if not (d / f"season_{s}.npy").exists() and time.monotonic() - t0 > budget:
                ready = False
                continue
            S[s] = sample(d, s, lon, lat)
        y1 = c["failure_utc"][:4]
        mid = int(c["failure_utc"][5:7])
        fs = [f for f in sorted(d.glob("2*.npz")) if f.name[:4] != y1]
        if len(S) == 4 and fs:
            f = fs[-1]
            a = np.load(f)["c"] / 250.0
            h = np.mean([a[r + p, cc + q] for p in range(-2, 3) for q in range(-2, 3)], 0)
            v = g["vis"][r, cc].astype(bool)
            X.append(S[SEASON[int(f.name[4:6])]][v])
            Y.append(h[v])
        if len(S) == 4:
            rows.append((k, len(r), S))
    print("scenes ready", len(rows), "all read:", ready)
    X, Y = np.concatenate(X), np.concatenate(Y)
    q = np.isfinite(X) & (Y > 0)
    X, Y = X[q], Y[q]
    print("calibration points", len(X))
    e = np.arange(.02, 1.0, .04)
    med = np.array([np.median(Y[(X >= a) & (X < a + .04)]) if ((X >= a) & (X < a + .04)).sum() > 200 else np.nan for a in e])
    print("median HyP3 per seasonal class:", {round(float(a + .02), 2): round(float(b), 2) for a, b in zip(e, med) if np.isfinite(b)})
    g_ = np.isfinite(med)
    T = [float(np.interp(v, np.maximum.accumulate(med[g_]), e[g_] + .02)) for v in (.45, .71)]
    print("T45 %.2f, T71 %.2f" % tuple(T))
    out = []
    for k, n, S in rows:
        o = dict(case=k, points=n)
        for j, t in enumerate(T):
            for s in B.SEASONS:
                z = S[s][np.isfinite(S[s])]
                o[f"{s}_{'AB'[j]}"] = round(float((z >= t).mean()), 2) if len(z) else None
            v = [o[f"{s}_{'AB'[j]}"] for s in B.SEASONS if o[f"{s}_{'AB'[j]}"] is not None]
            o[f"blind_{'AB'[j]}"] = round(1 - float(np.mean(v)), 2) if v else None
        out.append(o)
        print(o)
    with open(C / "blind_year.csv", "w", newline="") as h:
        w = csv.DictWriter(h, list(out[0]))
        w.writeheader()
        w.writerows(out)
