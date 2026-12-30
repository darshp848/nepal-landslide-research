"""Amendment 1, second part: large failures of the USGS list without a polygon there, with an outline published elsewhere. Adds to cases.json. No radar image is read."""
import json

import geopandas as gpd
import numpy as np
from pyproj import Transformer
from shapely.geometry import Polygon, mapping

C = "./data/s1slc/coh"
cases = json.load(open(f"{C}/cases.json"))


def add(k, p, t0, tier, src, upper, note, vol):
    p = p.buffer(0)
    cases[k] = dict(geometry=mapping(p), failure_utc=t0, time_exact=True, tier=tier, upper=upper, source=src, note=note, volume_m3=vol, centre=[round(p.centroid.x, 5), round(p.centroid.y, 5)])
    m = gpd.GeoSeries([p], crs=4326)
    print(k, tier, t0, cases[k]["centre"], "km2 %.3f" % (m.to_crs(m.estimate_utm_crs()).area.iloc[0] / 1e6))


g = gpd.read_file(f"zip://{C}/outlines/peters.zip!dem_diff_source_sar_diff_total/dem_diff_source_sar_diff_total.shp")
add("peters_2023",g[g["name"] == "source"].to_crs(4326).geometry.iloc[0], "2023-09-14T02:06", "A", "USGS 10.5066/P13WIS6X, source", False, "ice and rock", 6.1e6)
# Hitardalur: landslide without its deposition area on Fig. 6b of Dabiri et al. 2020 (degree ticks), read at 500 dpi
q = np.array([(383, 300), (392, 285), (405, 283), (415, 292), (425, 283), (433, 285), (435, 303), (455, 318), (470, 330), (490, 343), (480, 365), (460, 378), (443, 385), (430, 375), (418, 375), (412, 350),
              (398, 330), (382, 318)], float)
add("hitardalur_2018", Polygon(np.c_[-(22 + 8.4 / 60) + (q[:, 0] - 353) / 101.25 / 60, 64 + 47 / 60 + 38 / 3600 - (q[:, 1] - 282) / 237.5 / 60]), "2018-07-07T05:16", "B", "Dabiri et al. 2020, 10.3390/app10175848, Fig. 6b",
    True, "RESULT KNOWN: the Icelandic Met Office published that the source lost coherence between 23 June and 5 July 2018", 13.5e6)
# Matai'an: erosion area on Fig. 2b of Chao and Yang 2026 (TWD97 grid), read at 400 dpi
q = np.array([(138, 185), (165, 170), (190, 155), (230, 147), (255, 125), (290, 113), (320, 105), (370, 112), (410, 113), (430, 125), (405, 160), (385, 190), (365, 225), (345, 255), (320, 285), (300, 300),
              (265, 300), (230, 295), (195, 272), (170, 240), (145, 210)], float)
t = Transformer.from_crs(3826, 4326, always_xy=True)
add("mataian_2025", Polygon([t.transform(278000 + (x - 52) / .15, 2625000 - (y - 77) / .14875) for x, y in q]), "2025-07-21T09:53", "B", "Chao and Yang 2026, 10.1007/s10346-026-02767-0, Fig. 2b", False,
    "forest; cracks widened for over a year", 308e6)
json.dump(cases, open(f"{C}/cases.json", "w"), indent=1)
print(len(cases), "cases")
