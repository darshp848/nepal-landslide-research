"""Exact range-Doppler geometry from the annotation orbits and a layover / shadow test on GLO-30, per track.

For each track: resample the DEM to a grid aligned with range (10 m), find zero-Doppler time and slant range for each cell,
then along every range line
  active layover : slant range decreases outward;  passive layover : slant range value also occurs elsewhere on the line
  shadow         : elevation angle (seen from the satellite) below the running maximum
Results are put back on the 20 m UTM study grid and saved with the look vector and range-stretch factor."""
import json
import pathlib
import re

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from scipy.interpolate import CubicHermiteSpline
from scipy.ndimage import map_coordinates

R = pathlib.Path(".")
D = R / "data/s1slc"
C = 299792458.0
W, E, S, N, RES = 325000, 385000, 3112000, 3148000, 20.0
SHAPE = (int((N - S) / RES), int((E - W) / RES))
TR = from_origin(W, N, RES, RES)
ANN = {19: "burst_019_20260824.xml", 121: "burst_121_20260819.xml", 85: "burst_085_20260816.xml"}
SW = {19: "IW1", 121: "IW3", 85: "IW2"}


def orbit(path, sw):
    t = (D / path).read_text(encoding="utf8", errors="replace")
    i = next(m.start() for m in re.finditer("<orbitList", t) if f"<swath>{sw}</swath>" in t[t.rfind("<adsHeader>", 0, m.start()):m.start()])
    blk = t[i:t.index("</orbitList>", i)]
    ts, P, V = [], [], []
    for o in re.findall(r"<orbit>(.*?)</orbit>", blk, re.S):
        ts.append(np.datetime64(re.search(r"<time>(.*?)</time>", o).group(1)))
        q = [float(v) for v in re.findall(r"<[xyz]>(.*?)</[xyz]>", o)]
        P.append(q[:3])
        V.append(q[3:])
    t0 = ts[0]
    s = (np.array(ts) - t0) / np.timedelta64(1, "ns") * 1e-9
    f = CubicHermiteSpline(s, np.array(P), np.array(V))
    return f, f.derivative(), t0, s


def rdr(f, df, s, xyz, n=8):
    """Zero-Doppler time and slant range for ECEF points (…,3)."""
    c = xyz.reshape(-1, 3).mean(0)
    g = np.linspace(s[0], s[-1], 4000)
    tt = np.full(xyz.shape[:-1], g[np.argmin(((f(g) - c) ** 2).sum(1))])
    for _ in range(n):
        p, v = f(tt), df(tt)
        d = xyz - p
        num = (d * v).sum(-1)
        dt = num / (v * v).sum(-1)
        tt = tt + dt
        if np.abs(dt).max() < 1e-7:
            break
    return tt, np.sqrt(((xyz - f(tt)) ** 2).sum(-1))


if __name__ == "__main__":
    to_ecef = Transformer.from_crs(32645, 4978, always_xy=True)
    ds = rasterio.open(R / "data/radar/dem30.tif")
    dem = ds.read(1)
    dtf = ~ds.transform

    def height(x, y):
        c, r = dtf * (x, y)
        return map_coordinates(dem, [np.asarray(r) - 0.5, np.asarray(c) - 0.5], order=1, mode="nearest")

    xs, ys = W + RES * (np.arange(SHAPE[1]) + 0.5), N - RES * (np.arange(SHAPE[0]) + 0.5)
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y).astype("f4")
    gy, gx = np.gradient(Z, -RES, RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype("f4")
    aspect = (np.degrees(np.arctan2(-gx, -gy)) % 360).astype("f4")
    gj = json.load(open(R / "data/source.geojson"))["features"][0]["geometry"]
    src = rasterize([transform_geom("EPSG:4326", "EPSG:32645", gj)], SHAPE, transform=TR).astype(bool)
    print("source px", src.sum(), "area km2", src.sum() * RES**2 / 1e6, "slope", np.median(slope[src]), "aspect", np.median(aspect[src]))
    out = dict(z=Z, slope=slope, aspect=aspect, src=src, T=np.array([W, N, RES]))
    x0, y0 = 355364.0, 3130032.0
    summary = {}
    for trk, ann in ANN.items():
        f, df, t0, s = orbit(ann, SW[trk])
        # look vector at the source, ground to satellite, in local UTM axes
        h0 = float(height(np.array([x0]), np.array([y0]))[0])
        g = np.array(to_ecef.transform(x0, y0, h0))
        tt, rr = rdr(f, df, s, g[None])
        sat = f(tt[0])
        eps = 100.0
        ax = np.stack([np.array(to_ecef.transform(x0 + a, y0 + b, h0 + c)) - g for a, b, c in
                       ((eps, 0, 0), (0, eps, 0), (0, 0, eps))]) / eps
        ax /= np.linalg.norm(ax, axis=1, keepdims=True)
        los = ax @ ((sat - g) / np.linalg.norm(sat - g))
        inc = np.degrees(np.arccos(los[2]))
        ux, uy = -los[0] / np.hypot(*los[:2]), -los[1] / np.hypot(*los[:2])  # ground-range direction, away from satellite
        # aligned grid
        d = 10.0
        u = np.arange(-45000, 45000, d)
        v = np.arange(-40000, 40000, d * 2)
        U, V = np.meshgrid(u, v)
        GX, GY = x0 + U * ux - V * uy, y0 + U * uy + V * ux
        H = height(GX, GY).astype("f8")
        rng, ang = np.empty(H.shape, "f8"), np.empty(H.shape, "f8")
        for i in range(0, len(v), 200):
            xyz = np.stack(to_ecef.transform(GX[i:i + 200], GY[i:i + 200], H[i:i + 200]), -1)
            tt, r_ = rdr(f, df, s, xyz)
            rng[i:i + 200] = r_
            p = f(tt)
            ang[i:i + 200] = np.arccos(np.clip(((p - xyz) * p).sum(-1) / (r_ * np.linalg.norm(p, axis=-1)), -1, 1))
        active = np.gradient(rng, axis=1) <= 0
        fwd = np.maximum.accumulate(rng, axis=1)
        bwd = np.minimum.accumulate(rng[:, ::-1], axis=1)[:, ::-1]
        lay = active | (rng < fwd - 1e-6) | (rng > bwd + 1e-6)
        shadow = ang < np.maximum.accumulate(ang, axis=1) - 1e-9
        stretch = np.gradient(rng, axis=1) / d  # slant metres per ground metre = sin(inc - slope in range direction)
        dx, dy = X - x0, Y - y0
        iu, iv = (dx * ux + dy * uy - u[0]) / d, (-dx * uy + dy * ux - v[0]) / (d * 2)

        def back(a, order=0):
            return map_coordinates(a.astype("f4"), [iv, iu], order=order, mode="nearest")

        L, SH, ST = back(lay) > 0.5, back(shadow) > 0.5, back(stretch, 1)
        # LOS sensitivity to downslope motion
        sl, asp = np.radians(slope), np.radians(aspect)
        ds_ = np.cos(sl) * np.sin(asp) * los[0] + np.cos(sl) * np.cos(asp) * los[1] - np.sin(sl) * los[2]
        good = ~L & ~SH & (ST >= 0.3)
        out.update({f"lay{trk}": L, f"sha{trk}": SH, f"str{trk}": ST.astype("f4"), f"sen{trk}": ds_.astype("f4"), f"los{trk}": los})
        near = np.hypot(dx, dy) < 15000
        dom = near & (slope > 25) & (Z > 4000)
        q = dict(inc=float(inc), los_enu=[round(float(k), 3) for k in los], layover=float(L[src].mean()), shadow=float(SH[src].mean()),
                 stretch_median=float(np.median(ST[src])), well_seen=float(good[src].mean()), sens_median=float(np.median(ds_[src])),
                 stretch_p10_p90=[float(k) for k in np.percentile(ST[src], [10, 90])], domain_well_seen=float(good[dom].mean()))
        summary[trk] = q
        print(trk, json.dumps(q))
    np.savez_compressed(D / "geom.npz", **out)
    json.dump(summary, open(D / "geometry_summary.json", "w"), indent=1)
