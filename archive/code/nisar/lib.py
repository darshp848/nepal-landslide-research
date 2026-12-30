"""Shared helpers: load GUNW windows, terrain, radar geometry, glacier mask, detection rule.

load(..., blind=True) blanks everything within 5 km of the source, so rule tuning cannot see it."""
import glob
import json
import os

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from scipy.interpolate import RegularGridInterpolator

ROOT = "."
D = f"{ROOT}/data/nisar"
SX, SY = 355425.0, 3130079.0  # scar centroid, used only to blank it (tuning) or to score it (evaluation)
BLIND_R = 5000.0
SRC = f"{ROOT}/data/optical/source_refined.geojson"


def pairs(track=None, crid=None):
    out = []
    for f in sorted(glob.glob(f"{D}/gunw/*.npz")):
        t, a, b, c, v = os.path.basename(f)[:-4].split("_")
        if (track in (None, t)) and (crid is None or c in crid):
            out.append(dict(track=t, d1=a, d2=b, crid=c, ver=v, file=f,
                            dt=(np.datetime64(f"{b[:4]}-{b[4:6]}-{b[6:]}") - np.datetime64(f"{a[:4]}-{a[4:6]}-{a[6:]}")).astype(int)))
    return out


def load(p, wrapped=False, blind=False):
    z = np.load(p["file"])
    skip = () if wrapped else ("wrapped_i2", "coh20_u1")
    o = {k: z[k] for k in z.files if k not in skip}
    o.update(p)
    if blind:
        X, Y = np.meshgrid(o["x80"], o["y80"])
        near = np.hypot(X - SX, Y - SY) < BLIND_R
        for k in ("unwrappedPhase", "coherenceMagnitude", "po_alongTrackOffset", "po_slantRangeOffset", "po_correlationSurfacePeak"):
            o[k] = np.where(near, np.nan, o[k])
        o["near"] = near
        if wrapped:
            X, Y = np.meshgrid(o["x20"], o["y20"])
            near = np.hypot(X - SX, Y - SY) < BLIND_R
            o["wrapped_i2"] = np.where(near, -32768, o["wrapped_i2"])
    return o


def transform(x, y):
    dx = x[1] - x[0]
    return from_origin(x[0] - dx / 2, y[0] + dx / 2, dx, dx)


def dem_on(x, y, smooth=0):
    """GLO-30 heights at the given pixel centres (bilinear)."""
    with rasterio.open(f"{ROOT}/data/radar/dem30.tif") as s:
        c0, r0 = (x.min() - 7000 - s.bounds.left) // 30, (s.bounds.top - y.max() - 7000) // 30
        w = rasterio.windows.Window(int(c0), int(r0), int((np.ptp(x) + 14000) // 30), int((np.ptp(y) + 14000) // 30))
        h = s.read(1, window=w).astype("f8")
        t = s.window_transform(w)
    if smooth:
        h = ndi.gaussian_filter(h, smooth)
    X, Y = np.meshgrid(x, y)
    return ndi.map_coordinates(h, [(t.f - Y) / 30 - 0.5, (X - t.c) / 30 - 0.5], order=1, mode="nearest"), h, t


def slope_aspect(h, dx):
    gy, gx = np.gradient(h, dx)
    gy = -gy  # rows run south
    return np.degrees(np.arctan(np.hypot(gx, gy))), np.degrees(np.arctan2(-gx, -gy)) % 360, gx, gy


def los(o):
    """Unit vector ground to sensor and incidence angle on the 80 m grid."""
    X, Y = np.meshgrid(o["x80"], o["y80"])
    out = []
    for k in ("rg_losUnitVectorX", "rg_losUnitVectorY", "rg_incidenceAngle"):
        f = RegularGridInterpolator((o["rg_y"][::-1], o["rg_x"]), o[k][0][::-1], bounds_error=False, fill_value=None)
        out.append(f((Y, X)))
    return out[0], out[1], np.sqrt(1 - out[0] ** 2 - out[1] ** 2), out[2]


def layover_shadow(x, y, lx, ly, inc):
    """0 clear, 1 layover (active or passive), 2 shadow; from the 30 m DEM along the range direction."""
    _, h, t = dem_on(x, y)
    ny, nx = h.shape
    az = np.arctan2(np.nanmean(lx), np.nanmean(ly))  # azimuth from ground to sensor
    ux, uy = np.sin(az), np.cos(az)
    th = np.radians(np.nanmean(inc))
    R, C = np.mgrid[0:ny, 0:nx].astype("f8")
    lay, sha = np.zeros(h.shape, bool), np.zeros(h.shape, bool)
    for s in list(range(30, 1500, 30)) + list(range(1500, 6001, 90)):
        d = s / 30.0
        toward = ndi.map_coordinates(h, [R - uy * d, C + ux * d], order=1, mode="nearest")
        away = ndi.map_coordinates(h, [R + uy * d, C - ux * d], order=1, mode="nearest")
        sha |= (toward - h) / s > np.tan(np.pi / 2 - th)
        # slant coordinate rho = g sin(th) - h cos(th), g measured away from the sensor
        lay |= (s * np.sin(th) - (away - h) * np.cos(th)) <= 0
        lay |= (-s * np.sin(th) - (toward - h) * np.cos(th)) >= 0
    m = np.where(sha, 2, np.where(lay, 1, 0)).astype("u1")
    X, Y = np.meshgrid(x, y)
    k = max(1, int(round((x[1] - x[0]) / 30)))
    fr = [ndi.uniform_filter((m == v).astype("f4"), k) for v in (1, 2)]
    rc = [((t.f - Y) / 30 - 0.5), ((X - t.c) / 30 - 0.5)]
    a, b = (ndi.map_coordinates(q, rc, order=1, mode="nearest") for q in fr)
    return a, b  # layover fraction, shadow fraction of each output pixel


def rgi_mask(x, y):
    g = gpd.read_file(f"{D}/rgi7_clip.geojson")
    return ~geometry_mask(g.geometry, (len(y), len(x)), transform(x, y))


def source_mask(x, y, zone="scar", touched=False):
    g = gpd.read_file(SRC).to_crs(32645)
    g = g[g.zone == zone]
    return ~geometry_mask(g.geometry, (len(y), len(x)), transform(x, y), all_touched=touched)


def tropo(o, h):
    """Hydrostatic + wet differential tropospheric phase from the product cube at terrain height."""
    X, Y = np.meshgrid(o["x80"], o["y80"])
    c = o["rg_wetTroposphericPhaseScreen"] + o["rg_hydrostaticTroposphericPhaseScreen"]
    f = RegularGridInterpolator((o["rg_h"], o["rg_y"][::-1], o["rg_x"]), c[:, ::-1], bounds_error=False, fill_value=None)
    return f((h, Y, X))


def save_json(name, obj):
    with open(f"{D}/{name}.part", "w") as f:
        json.dump(obj, f, indent=1, default=float)
    os.replace(f"{D}/{name}.part", f"{D}/{name}")
