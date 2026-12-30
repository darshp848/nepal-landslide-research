"""R05 support: "did this watched slope move?" One outline (the scar's shape, turned to face the slope), one reading per pair. No network, no thresholds beyond PAR."""
import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.affinity import rotate, translate

ROOT = "."
PX = 80.0
PAR = dict(min_share=0.11, r0=500.0, r1=1500.0, ring_min=0.25, cmin=0.2, vis=0.5, max_m=30.0, slope=(25.0, 60.0), coh2=0.30, wait=0)
C0 = 299792458.0
H = 26  # half size of a template in 80 m cells: outline radius plus ring
_g = gpd.read_file(f"{ROOT}/data/optical/source_refined.geojson").to_crs(32645)
SCAR = _g[_g.zone == "scar"].geometry.union_all()
SCAR = translate(SCAR, -SCAR.centroid.x, -SCAR.centroid.y)
SCAR_ASPECT = 279.0  # from attack6.log: mean aspect of the visible scar
_tpl = {}


def template(aspect):
    """Outline and ring masks on 80 m cells, centred on a cell, for an outline turned from the scar's aspect to this one (10 degree steps)."""
    k = int(round(aspect / 10.0)) % 36
    if k not in _tpl:
        p = rotate(SCAR, -(k * 10.0 - SCAR_ASPECT), origin=(0, 0))  # aspect runs clockwise, shapely turns anticlockwise
        n = 2 * H + 1
        m = ~geometry_mask([p], (n, n), from_origin(-(H + 0.5) * PX, (H + 0.5) * PX, PX, PX))
        d = ndi.distance_transform_edt(~m) * PX
        _tpl[k] = (m, (d >= PAR["r0"]) & (d <= PAR["r1"]))
    return _tpl[k]


def downhill(T):
    """Range change per unit of downslope motion (positive: away from the radar)."""
    gx, gy = T["gx"].astype("f8"), T["gy"].astype("f8")
    g2 = gx ** 2 + gy ** 2
    lz = np.sqrt(np.clip(1 - T["lx"] ** 2 - T["ly"] ** 2, 0, 1))
    return -((-gx) * T["lx"] + (-gy) * T["ly"] + (-g2) * lz) / (np.sqrt(g2 + g2 ** 2) + 1e-12)


def aspect_at(T, r, c, n=6):
    s = (slice(max(r - n, 0), r + n + 1), slice(max(c - n, 0), c + n + 1))
    return float(np.degrees(np.arctan2(-np.nanmean(T["gx"][s]), -np.nanmean(T["gy"][s]))) % 360)


def outline(T, r, c):
    """Static facts of an outline centred on cell (r, c); None if it leaves the window."""
    if min(r, c) < H or r + H >= T["h"].shape[0] or c + H >= T["h"].shape[1]:
        return None
    a = aspect_at(T, r, c)
    m, q = template(a)
    s = (slice(r - H, r + H + 1), slice(c - H, c + H + 1))
    ice = T["rgi"][s].astype(bool)
    vis = (T["lay"][s] + T["sha"][s] < PAR["vis"]) & np.isfinite(T["lx"][s])
    return dict(r=int(r), c=int(c), aspect=a, slope=float(np.nanmedian(T["slope"][s][m])), ice=float(ice[m].mean()), vis=float((vis & ~ice)[m].mean()), elev=float(np.nanmean(T["h"][s][m])))


def sample(T, n, seed, forbid=None, tries=60000):
    """Random separate ice-free outlines: centre uniform over cells of 25-60 degrees off glaciers; visibility is NOT asked for."""
    lo, hi = PAR["slope"]
    ok = (T["slope"] >= lo) & (T["slope"] <= hi) & ~T["rgi"].astype(bool)
    if forbid is not None:
        ok &= ~forbid
    rr, cc = np.where(ok)
    g = np.random.default_rng(seed)
    used, out = np.zeros(ok.shape, bool), []
    for i in g.permutation(len(rr))[:tries]:
        o = outline(T, rr[i], cc[i])
        if o is None or o["ice"] > 0 or not lo <= o["slope"] <= hi:
            continue
        s = (slice(o["r"] - H, o["r"] + H + 1), slice(o["c"] - H, o["c"] + H + 1))
        m = template(o["aspect"])[0]
        if (used[s] & m).any():
            continue
        used[s] |= m
        out.append(o)
        if len(out) == n:
            break
    return out


def valid(L, T):
    """A cell counts when both offset layers are finite, not zero and below 30 m, it is visible and off glaciers."""
    ok = (T["lay"] + T["sha"] < PAR["vis"]) & ~T["rgi"].astype(bool)
    for g in L:
        ok = ok & np.isfinite(g) & (g != 0) & (np.abs(g) < PAR["max_m"])
    return ok


def read_offset(L, ok, cd, o):
    """Reading of one outline in one pair, cm along the line of sight: median of its usable cells minus the median of its ring. sign: +1 downslope = range increase."""
    m, q = template(o["aspect"])
    s = (slice(o["r"] - H, o["r"] + H + 1), slice(o["c"] - H, o["c"] + H + 1))
    k, kr = ok[s] & m, ok[s] & q
    share, ring = float(k.sum() / m.sum()), float(kr.sum() / q.sum())
    out = dict(share=share, ring=ring, c=None, v=None, l2=None, l3=None, why="")
    if share < PAR["min_share"]:
        out["why"] = "cells"
        return out
    if ring < PAR["ring_min"]:
        out["why"] = "ring"
        return out
    out["c"] = float(np.median(cd[s][k]))
    a, b = (100.0 * (np.median(g[s][k].astype("f8")) - np.median(g[s][kr].astype("f8"))) for g in L)
    g = 0.5 * (L[0][s].astype("f8") + L[1][s])
    out.update(v=float(100.0 * (np.median(g[k]) - np.median(g[kr]))), l2=float(a), l3=float(b), mad=float(148.26 * np.median(np.abs(g[k] - np.median(g[k])))))
    if abs(out["c"]) < PAR["cmin"]:
        out["why"] = "blind"
        return out
    out["down"] = float(np.sign(out["c"]) * out["v"])
    return out
