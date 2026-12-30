"""Reads one NISAR displacement-offset file (GOFF, level 2) around a listed area.

Layout: JPL D-105010 Rev C, 8 November 2024. Tested on made-up files only, never on a real one."""
from dataclasses import dataclass

import h5py
import numpy as np
from pyproj import Transformer

GRID = "science/LSAR/GOFF/grids/frequencyA"
IDENT = "science/LSAR/identification"
CUBE = "science/LSAR/GOFF/metadata/radarGrid"
LAYERS = ("layer1", "layer2", "layer3")
FIELDS = {"range": "slantRangeOffset", "along_track": "alongTrackOffset"}
PARAMS = "science/LSAR/GOFF/metadata/processingInformation/parameters"
CUBE_HEIGHT_M = 3000  # the sight line hardly changes with height, so one typical height is enough


class NotUsable(Exception):
    """The file cannot answer the question. The message is plain text for the user."""


@dataclass
class Window:
    x: np.ndarray             # east of cell centres, metres
    y: np.ndarray             # north, decreasing
    inside: np.ndarray        # cells of the area
    listed: np.ndarray        # cells of any listed area
    offsets: dict             # (layer, component) -> metres, nan where unusable
    los: np.ndarray           # unit vector from the ground to the satellite: east, north, up
    incidence: float
    track: int
    direction: str
    urgent: bool
    first: str
    second: str
    granule: str
    window: dict              # layer -> ground width of the matching window in metres, across and along the track; empty if not stated


def _text(v):
    v = v[()] if isinstance(v, h5py.Dataset) else v
    if isinstance(v, np.ndarray):
        v = v.ravel()[0]
    return v.decode() if isinstance(v, bytes) else str(v)


def in_polygon(px, py, corners):
    c, hit = np.asarray(corners, float), np.zeros(np.broadcast(px, py).shape, bool)
    for (x1, y1), (x2, y2) in zip(c, np.roll(c, -1, 0)):
        if y1 != y2:
            hit ^= ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
    return hit


def mask_ok(m):
    """Three digits: water, strip of the first image, strip of the second image. Zero in a strip digit means no valid sample."""
    m = np.asarray(m).astype(int)
    return (m != 255) & (m < 100) & (m // 10 % 10 > 0) & (m % 10 > 0)


def _sight_line(h, cx, cy):
    c = h[CUBE]
    x, y, z = (c[k][()] for k in ("xCoordinates", "yCoordinates", "heightAboveEllipsoid"))
    k, r, q = np.argmin(abs(z - CUBE_HEIGHT_M)), np.argmin(abs(y - cy)), np.argmin(abs(x - cx))
    e, n, i = (float(c[f][k, r, q]) for f in ("losUnitVectorX", "losUnitVectorY", "incidenceAngle"))
    if not np.isfinite([e, n, i]).all():
        raise NotUsable("the file gives no viewing direction for this area")
    return np.array([e, n, np.sqrt(max(0.0, 1 - e * e - n * n))]), i


def _windows(h, incidence, cx, cy):
    try:
        P, c = h[f"{PARAMS}/pixelOffsets/frequencyA"], h[CUBE]
        R = h[f"{PARAMS}/reference/frequencyA"]
        k, r, q = np.argmin(abs(c["heightAboveEllipsoid"][()] - CUBE_HEIGHT_M)), np.argmin(abs(c["yCoordinates"][()] - cy)), np.argmin(abs(c["xCoordinates"][()] - cx))
        across = float(R["slantRangeSpacing"][()]) / np.sin(np.radians(incidence))
        along = float(R["zeroDopplerTimeSpacing"][()]) * float(c["groundTrackVelocity"][k, r, q])
        w = {la: (across * int(P[la]["slantRangeWindowSize"][()]), along * int(P[la]["alongTrackWindowSize"][()])) for la in LAYERS if la in P}
    except KeyError:
        return {}
    return w if all(20 < m < 5000 for v in w.values() for m in v) else {}


def read(path, area, areas, reach_m, max_abs_m):
    try:
        h = h5py.File(path, "r")
    except OSError:
        raise NotUsable("this is not an HDF5 file, or it was cut off while downloading") from None
    with h:
        try:
            return _read(h, area, areas, reach_m, max_abs_m)
        except KeyError as e:
            raise NotUsable(f"the file does not have the expected layout: {e.args[0]}") from None
        except (OSError, RuntimeError):
            raise NotUsable("part of the file is damaged and cannot be read; download it again") from None


def _read(h, area, areas, reach_m, max_abs_m):
    kind = _text(h[f"{IDENT}/productType"])
    if kind != "GOFF":
        raise NotUsable(f"this is a {kind} file; the movement step reads GOFF files only")
    G = h[f"{GRID}/pixelOffsets"]
    pol = next((p for p in ("HH", "VV") if p in G), None)
    if pol is None:
        raise NotUsable("no HH or VV offsets in this file")
    first = G[f"{pol}/layer1"]
    x, y = (first if "xCoordinates" in first else G)["xCoordinates"][()], (first if "yCoordinates" in first else G)["yCoordinates"][()]
    epsg = int((first if "projection" in first else G)["projection"][()])
    to = Transformer.from_crs(4326, epsg, always_xy=True)
    outline = {a.id: np.column_stack(to.transform(*np.array(a.outline, float).T)) for a in [area, *areas]}
    o, half = outline[area.id], abs(x[1] - x[0]) / 2
    lo, hi = o.min(0), o.max(0)
    if hi[0] < x.min() or lo[0] > x.max() or hi[1] < y.min() or lo[1] > y.max():
        raise NotUsable("the area lies outside this file")
    if lo[0] < x.min() - half or hi[0] > x.max() + half or lo[1] < y.min() - half or hi[1] > y.max() + half:
        raise NotUsable("the area is cut by the edge of this file")
    c = np.where((x >= lo[0] - reach_m) & (x <= hi[0] + reach_m))[0]
    r = np.where((y >= lo[1] - reach_m) & (y <= hi[1] + reach_m))[0]
    w = np.s_[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
    x, y = x[c], y[r]
    X, Y = np.meshgrid(x, y)
    listed = np.zeros(X.shape, bool)
    for q in outline.values():
        listed |= in_polygon(X, Y, q)
    good = mask_ok(G["mask"][w])
    off = {}
    for la in LAYERS:
        if la not in G[pol]:
            continue
        for comp, f in FIELDS.items():
            d = G[f"{pol}/{la}/{f}"]
            unit = _text(d.attrs.get("units", "meters"))
            if not unit.startswith("met"):
                raise NotUsable(f"offsets are in {unit}, expected metres")
            v = d[w].astype("f8")
            v[~(good & np.isfinite(v) & (v != 0) & (np.abs(v) <= max_abs_m))] = np.nan  # an exact zero is a gap, not a reading
            off[la, comp] = v
    los, inc = _sight_line(h, *o.mean(0))
    I = h[IDENT]
    return Window(x, y, in_polygon(X, Y, o), listed, off, los, inc, int(I["trackNumber"][()]), _text(I["orbitPassDirection"]).capitalize(),
                  _text(I["isUrgentObservation"]).lower() == "true", _text(I["referenceZeroDopplerStartTime"])[:10],
                  _text(I["secondaryZeroDopplerStartTime"])[:10], _text(I["granuleId"]) if "granuleId" in I else "", _windows(h, inc, *o.mean(0)))
