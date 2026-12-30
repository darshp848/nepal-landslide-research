"""Rock and ice control patches for the Sentinel-2 tests (rules fixed in optical_test_plan.md), stable ground, and window centres."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from scipy import ndimage as ndi
from rasterio.features import rasterize
from shapely.affinity import translate
from zones import ZONES


def build(B=ol.WIDE):
    import zarr
    f = f"{ol.DATA}/landice.npz"
    T, sh = ol.grid(B, 10); dem = ol.dem_on(B, 10)
    if not os.path.exists(f):
        os.environ["SSL_CERT_FILE"] = os.environ.get("CURL_CA_BUNDLE", os.environ.get("SSL_CERT_FILE", ""))
        g = zarr.open_group("https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr",
                            mode="r", storage_options={"client_kwargs": {"trust_env": True}})
        x, y = g["x"][:], g["y"][:]; ice = g["landice"][:] == 1
        xs, ys = B[0] + 5 + 10 * np.arange(sh[1]), B[3] - 5 - 10 * np.arange(sh[0])
        np.savez_compressed(f, ice=ice[np.rint((y[0] - ys) / 120).astype(int)[:, None], np.rint((xs - x[0]) / 120).astype(int)[None]])
    ice = np.load(f)["ice"]
    s, _ = ol.slope_aspect(dem, 10, 2); gy, gx = np.gradient(ndi.gaussian_filter(dem, 2), 10)
    scar = ol.zones()["scar"]
    out = dict(rock=[], ice=[])
    for kind, z in (("rock", ZONES["rock"]), ("ice", ZONES["ice_front"])):
        c0 = z.centroid; c = []
        for X in np.arange(B[0] + 500, B[2] - 500, 100):
            for Y in np.arange(B[1] + 500, B[3] - 500, 100):
                if np.hypot(X - 355425, Y - 3130079) < 1500: continue
                p = translate(z, X - c0.x, Y - c0.y); b = p.bounds
                i0, i1, j0, j1 = int((b[0] - B[0]) / 10), int((b[2] - B[0]) / 10) + 1, int((B[3] - b[3]) / 10), int((B[3] - b[1]) / 10) + 1
                sl = (slice(j0, j1), slice(i0, i1)); m = rasterize([p], (j1 - j0, i1 - i0), transform=ol.from_origin(B[0] + 10 * i0, B[3] - 10 * j0, 10, 10)).astype(bool)
                fi, el = ice[sl][m].mean(), dem[sl][m].mean(); mx, my = gx[sl][m].mean(), gy[sl][m].mean(); ms = s[sl][m].mean(); asp = np.degrees(np.arctan2(-mx, my)) % 360
                if kind == "rock": good = fi == 0 and 4000 <= el <= 5500 and 30 <= ms <= 50 and 225 <= asp <= 345
                else: good = fi >= .9 and 4700 <= el <= 5600 and 12 <= ms <= 45
                if good: c.append((abs(ms - (41 if kind == "rock" else 35)) / 10 + abs(el - (4850 if kind == "rock" else 5050)) / 300, X, Y, el, ms, asp))
        keep = []
        for q in sorted(c):
            if all(np.hypot(q[1] - k[1], q[2] - k[2]) >= 500 for k in keep): keep.append(q)
        out[kind] = [dict(id=f"{kind[0].upper()}{n + 1:02d}", x=float(k[1]), y=float(k[2]), elev=round(float(k[3])), slope=round(float(k[4]), 1), aspect=round(float(k[5]))) for n, k in enumerate(keep)]
    json.dump(out, open(f"{ol.DATA}/controls_s2.json", "w"), indent=1)
    return out


def centres(B=ol.WIDE, step=5):
    """Window centres (row, col) and labels for every zone and control, plus a stable-ground sample."""
    C = json.load(open(f"{ol.DATA}/controls_s2.json")); T, sh = ol.grid(B, 10); P = {}
    geoms = dict(ZONES); 
    for k, z in (("rock", ZONES["rock"]), ("ice", ZONES["ice_front"])):
        for c in C[k]: geoms[c["id"]] = translate(z, c["x"] - z.centroid.x, c["y"] - z.centroid.y)
    for n, z in geoms.items():
        m = rasterize([z], sh, transform=T).astype(bool); j, i = np.where(m); q = (j % step == 0) & (i % step == 0); P[n] = np.c_[j[q], i[q]]
    dem = ol.dem_on(B, 10); s, _ = ol.slope_aspect(dem, 10, 2); ice = np.load(f"{ol.DATA}/landice.npz")["ice"]
    bad = ndi.binary_dilation(ice, iterations=8) | (s >= 35) | (dem > 5600)
    zz = ol.zones(); 
    for z in zz.values(): bad |= rasterize([z.buffer(200)], sh, transform=T).astype(bool)
    ok = ndi.uniform_filter((~bad).astype("f4"), 33) > .8
    j, i = np.where(ok); q = (j % 16 == 0) & (i % 16 == 0) & (j > 30) & (i > 30) & (j < sh[0] - 30) & (i < sh[1] - 30)
    P["stable"] = np.c_[j[q], i[q]]
    return P


if __name__ == "__main__":
    o = build(); print({k: len(v) for k, v in o.items()}); P = centres(); print({k: len(v) for k, v in P.items() if k in ZONES or k == "stable"})
