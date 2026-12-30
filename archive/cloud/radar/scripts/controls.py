"""Pick control discs (500 m radius) matched to the failed slope. Rules are those of preregistered_tests.md section B."""
import json
import os

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from scipy.signal import fftconvolve

import geometry as G

D = G.D
# window read from every scene, UTM 45N; every pixel of it is on a 40 m grid
WIN = (321000, 3088000, 411000, 3164000)
RES = 40
T40 = rasterio.transform.from_origin(WIN[0], WIN[3], RES, RES)
SH = ((WIN[3] - WIN[1]) // RES, (WIN[2] - WIN[0]) // RES)
TR = {"85A": "S1_85A", "19D": "S1_19D", "121D": "S1_121D"}


def regrid(a, T, how):
    out = np.zeros(SH, "float32")
    reproject(a.astype("float32"), out, src_transform=T, src_crs="EPSG:32645", dst_transform=T40, dst_crs="EPSG:32645", resampling=how)
    return out


def worldcover():
    p = D + "wc40.npy"
    if os.path.exists(p):
        return np.load(p)
    out = np.zeros(SH, "float32")
    # WorldCover tiles are 3 x 3 degrees named by the lower-left corner: N27E084 covers 27-30 N, 84-87 E
    u = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E084_Map.tif"
    from rasterio.windows import from_bounds
    from rasterio.warp import transform_bounds
    with rasterio.open(u) as s:
        b = transform_bounds("EPSG:32645", "EPSG:4326", *WIN)
        w = from_bounds(b[0] - .01, b[1] - .01, b[2] + .01, b[3] + .01, s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w)
        t = s.window_transform(w)
    reproject((a == 70).astype("float32"), out, src_transform=t, src_crs="EPSG:4326", dst_transform=T40, dst_crs="EPSG:32645", resampling=Resampling.average)
    np.save(p, out)
    return out


def main():
    with rasterio.open(D + "dem30.tif") as s:
        z30, T = s.read(1), s.transform
    dx, dy = G.terrain(z30, 30)
    gm = np.hypot(dx, dy)
    z = regrid(z30, T, Resampling.bilinear)
    slope = regrid(np.degrees(np.arctan(gm)), T, Resampling.bilinear)
    # aspect as unit vectors of the downslope direction
    e, n = regrid(-dx / np.maximum(gm, 1e-6), T, Resampling.bilinear), regrid(-dy / np.maximum(gm, 1e-6), T, Resampling.bilinear)
    ice = worldcover()
    src = gpd.read_file(D + "source.geojson").to_crs(32645)
    sm = geometry_mask(src.geometry, SH, T40, invert=True)
    img = {}
    gs = G.geoms()
    for k, v in TR.items():
        p = D + f"img40_{k}.npy"
        if not os.path.exists(p):
            m = G.run(gs[v], z30, T)
            a = (m["inside"] & ~m["shadow"] & ~m["layover"]).astype("float32")
            np.save(p, regrid(a, T, Resampling.average) > 0.5)
        img[k] = np.load(p)
    ref = dict(slope=slope[sm].mean(), z=z[sm].mean(), ice=ice[sm].mean(), asp=np.degrees(np.arctan2(e[sm].mean(), n[sm].mean())) % 360)
    print("source px", sm.sum(), ref, {k: round(float(v[sm].mean()), 3) for k, v in img.items()})
    r = 500 / RES
    q = int(np.ceil(r))
    yy, xx = np.mgrid[-q:q + 1, -q:q + 1]
    disc = (yy ** 2 + xx ** 2 <= r * r).astype("float64")
    f = lambda a: fftconvolve(a, disc / disc.sum(), mode="same")
    ms, mz, mi, me, mn = f(slope), f(z), f(ice), f(e), f(n)
    masp = np.degrees(np.arctan2(me, mn)) % 360
    da = np.abs((masp - ref["asp"] + 180) % 360 - 180)
    ok = (np.abs(ms - ref["slope"]) <= 8) & (da <= 45) & (np.abs(mz - ref["z"]) <= 500) & (np.abs(mi - ref["ice"]) <= .3)
    X = T40.c + (np.arange(SH[1]) + .5) * RES
    Y = T40.f - (np.arange(SH[0]) + .5) * RES
    X, Y = np.meshgrid(X, Y)
    c = src.geometry.union_all().centroid
    far = np.hypot(X - c.x, Y - c.y) > 1500
    ok &= far & (f(sm.astype("float64")) < 1e-6)
    ok[:q + 1] = ok[-q - 1:] = False
    ok[:, :q + 1] = ok[:, -q - 1:] = False
    print("eligible centres", ok.sum())
    # seeded greedy thinning: the largest spacing (from 1000 m, i.e. no overlap) that still leaves at least 200 discs
    rng = np.random.default_rng(20261223)
    P = np.c_[X[ok], Y[ok]]
    # a disc counts only if at least 20 % of it is imaged in some orbit; per-orbit use needs the same bar
    fr = np.stack([f(img[k].astype("float64"))[ok] for k in TR], 1)
    order = rng.permutation(len(P))
    for sp in (1000, 900, 800, 700, 600, 500, 400, 300):
        sel = []
        for i in order:
            if all((P[i, 0] - P[j, 0]) ** 2 + (P[i, 1] - P[j, 1]) ** 2 >= sp * sp for j in sel):
                sel.append(i)
        n_orb = [int((fr[sel, k] >= .2).sum()) for k in range(3)]
        print("spacing", sp, "discs", len(sel), "with >=20% imaged per orbit", dict(zip(TR, n_orb)))
        if sp == 1000:
            first = list(sel)
        if min(n_orb) >= 200:
            break
    sel = np.array(sel)
    np.savez(D + "controls.npz", xy=P[sel], frac=fr[sel], spacing=sp, slope=ms[ok][sel], z=mz[ok][sel], ice=mi[ok][sel], asp=masp[ok][sel],
             src=sm, disc=disc, xy1000=P[first], ref=json.dumps({k: float(v) for k, v in ref.items()}))


if __name__ == "__main__":
    main()
