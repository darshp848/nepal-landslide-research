"""Compare every published source position with our scar outline, using the 30 m Copernicus DEM (read only)."""
import json
import math

import numpy as np
import rasterio
from rasterio.warp import transform
from shapely.geometry import Point, shape
from shapely.ops import transform as stf

R = "./"
PTS = {"Wang et al. as quoted by IJDRS (5308 m)": (28 + 16 / 60 + 48.36 / 3600, 85 + 32 / 60 + 58.57 / 3600),
       "HiRISK (~5000 m)": (28.288708, 85.528159), "Meena (5151 m)": (28.29041, 85.52985),
       "Li arXiv centroid (max 5221 m)": (28.28858, 85.52701), "Sah disc": (28.2853, 85.5252),
       "Pradhan": (28.2869, 85.5220), "USGS": (28.271, 85.515), "Seismica first arrivals": (28.298, 85.566),
       "Seismica back-projection": (28.2604, 85.5057)}
with rasterio.open(R + "data/radar/dem30.tif") as d:
    def xy(lat, lon):
        x, y = transform("EPSG:4326", d.crs, [lon], [lat])
        return x[0], y[0]
    g = shape(json.load(open(R + "data/source.geojson"))["features"][0]["geometry"])
    g = stf(lambda x, y, z=None: tuple(np.array(transform("EPSG:4326", d.crs, list(np.atleast_1d(x)), list(np.atleast_1d(y))))), g)
    tx, ty = xy(28.27222, 85.55183)
    for n, (la, lo) in PTS.items():
        x, y = xy(la, lo)
        z = next(d.sample([(x, y)]))[0]
        p = Point(x, y)
        print(f"{n}: {la:.4f}N {lo:.4f}E DEM {z:.0f} m; {'inside scar' if g.contains(p) else f'{g.distance(p):.0f} m outside scar'}; "
              f"{math.hypot(x - tx, y - ty) / 1000:.2f} km from Tsangbu Ri summit")
