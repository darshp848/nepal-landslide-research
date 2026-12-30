"""Repair found 23 Dec 2026 while preparing R05: the product's look vectors are true east/north, but win.terrain used them as map x/y. On UTM grids the two differ by
under 2 degrees; on the polar grid of Alaska by about 100. Here the vectors are turned onto the map axes first; the rest is the frozen win.terrain, unchanged."""
import numpy as np
from pyproj import Transformer

import win


def north_azimuth(x, y, epsg):
    """Map azimuth (degrees clockwise from +y) of true north at map points."""
    inv, fwd = Transformer.from_crs(epsg, 4326, always_xy=True), Transformer.from_crs(4326, epsg, always_xy=True)
    lo, la = inv.transform(x, y)
    x1, y1 = fwd.transform(lo, np.asarray(la) + 0.001)
    return np.degrees(np.arctan2(x1 - x, y1 - y))


class _Turned:
    """Stands in for the HDF5 file: same radar grid, look vectors turned to map axes."""

    def __init__(self, h5, epsg):
        R = h5["science/LSAR/GUNW/metadata/radarGrid"]
        self.d = {n: R[n][:] for n in ("xCoordinates", "yCoordinates", "heightAboveEllipsoid", "incidenceAngle")}
        X, Y = np.meshgrid(self.d["xCoordinates"], self.d["yCoordinates"])
        g = np.radians(north_azimuth(X, Y, epsg))
        e, n = R["losUnitVectorX"][:].astype("f8"), R["losUnitVectorY"][:].astype("f8")
        bad = ~((np.abs(e) < 2) & (np.abs(n) < 2))
        self.d["losUnitVectorX"] = np.where(bad, np.nan, e * np.cos(g) + n * np.sin(g))
        self.d["losUnitVectorY"] = np.where(bad, np.nan, -e * np.sin(g) + n * np.cos(g))

    def __getitem__(self, path):
        return self.d


def terrain(h5, key, x, y, epsg):
    g = float(north_azimuth(np.array([np.mean(x)]), np.array([np.mean(y)]), epsg)[0])
    if abs(g) < 3:
        return win.terrain(h5, key, x, y, epsg)
    try:
        return win.terrain(None, key + "map", x, y, epsg)  # cached
    except TypeError:
        return win.terrain(_Turned(h5, epsg), key + "map", x, y, epsg)
