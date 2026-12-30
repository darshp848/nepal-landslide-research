"""Are the product's look vectors in true east/north or in map x/y? Matters only on the polar grid (Alaska). Reads attributes and the cached terrain."""
import glob
import json

import numpy as np
from pyproj import Transformer

from win import W, open_h5

w = [q for q in json.load(open(f"{W}/windows.json"))["windows"] if q["id"] == "Alaska_ice2"][0]
h, f = open_h5(w["pairs"][0]["h5"])
R = h["science/LSAR/GUNW/metadata/radarGrid"]
for n in ("losUnitVectorX", "losUnitVectorY", "alongTrackUnitVectorX", "alongTrackUnitVectorY"):
    print(n, {k: (v.decode() if isinstance(v, bytes) else v) for k, v in R[n].attrs.items() if k in ("description", "long_name", "units")})
a = [float(np.nanmedian(np.where(np.abs(R[n][5]) < 2, R[n][5], np.nan))) for n in ("alongTrackUnitVectorX", "alongTrackUnitVectorY")]
print("flight azimuth from the vectors", round(np.degrees(np.arctan2(*a)) % 360, 1), "direction", w["dirn"])
h.close()
for r in ("Alaska_ice1", "Alaska_ice2", "Pamir_ice2"):
    j = json.load(open(sorted(glob.glob(f"{W}/res/{r}_*.json"))[0]))
    w = [q for q in json.load(open(f"{W}/windows.json"))["windows"] if q["id"] == r][0]
    fn = glob.glob(f"{W}/terrain/{j['track']}{j['dirn']}{j['frame']}_{int(j['x0'])}_{int(j['y0'])}_*.npz")[0]
    T = np.load(fn)
    az = np.degrees(np.arctan2(np.nanmean(T["lx"]), np.nanmean(T["ly"]))) % 360
    t = Transformer.from_crs(4326, j["epsg"], always_xy=True)
    (x0, y0), (x1, y1) = t.transform(w["lon"], w["lat"]), t.transform(w["lon"], w["lat"] + 0.01)
    print(r, j["epsg"], j["track"], j["dirn"], f"stored ground-to-sensor azimuth {az:.1f}; true north points to map azimuth {np.degrees(np.arctan2(x1 - x0, y1 - y0)) % 360:.1f}")
