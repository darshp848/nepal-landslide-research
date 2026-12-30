"""Amendment 1 to the case list: failures with a published source-area polygon in the USGS release 10.5066/P90VGCSK ver. 4.0 (ESEC). No radar image is read.
Adds to cases.json; the first list is kept as cases_v1.json. The entries of the first list are not touched."""
import json
import os
import shutil

import geopandas as gpd
from shapely.geometry import mapping

C = "./data/s1slc/coh"
E = f"{C}/outlines/esec"
if not os.path.exists(f"{C}/cases_v1.json"):
    shutil.copy(f"{C}/cases.json", f"{C}/cases_v1.json")
    shutil.copy(f"{C}/plan.json", f"{C}/plan_v1.json")
cases = json.load(open(f"{C}/cases_v1.json"))
ev = json.load(open(f"{E}/events.json", encoding="utf8"))
g = gpd.read_file(f"zip://{E}/gis.zip!GIS_shapefiles/event_outlines/event_outlines_WGS84.shp")
SHORT = {267: "villa_2017", 284: "ecstall_2022", 294: "ellsworth_2022", 286: "lamplugh_2022", 352: "iliamna_2023", 321: "fluchthorn_2023", 310: "shovi_2023"}
OUT = {}
for i, q in g.groupby("Event_id"):
    v = ev.get(str(i))
    s = q[q.Name.isin(["Area_source", "Area_source_best"])]
    if v is None or v["starttime"] < "2017" or not len(s):
        continue
    t = v["starttime"]
    t0 = f"{t[:4]}-{t[5:7]}-{t[8:10]}T{t[11:13]}:{t[13:15]}"
    area = float(s.Area.iloc[0])
    why = "below 0.04 km2" if area < 4e4 else "not rock" if "rock" not in v["type"] else "open pit" if "Mine" in v["name"] else None
    c = s.geometry.iloc[0].centroid
    if why is None:
        for k, o in cases.items():
            if abs(o["centre"][0] - c.x) < .05 and abs(o["centre"][1] - c.y) < .03 and abs(int(o["failure_utc"][:4]) - int(t0[:4])) < 1:
                why = f"already in the list as {k}"
    print(i, t0, v["name"].encode("ascii", "ignore").decode(), "|", v["type"], "| source km2", round(area / 1e6, 3), "|", why or "ADDED")
    if why is None:
        k = SHORT[int(i)]
        cases[k] = dict(geometry=mapping(s.geometry.iloc[0].buffer(0)), failure_utc=t0, time_exact=True, tier="A", upper=False, source=f"USGS 10.5066/P90VGCSK ver. 4.0, event {i}, {s.Name.iloc[0]}",
                        note=v["type"], volume_m3=v["volume"], centre=[round(c.x, 5), round(c.y, 5)])
json.dump(cases, open(f"{C}/cases.json", "w"), indent=1)
print(len(cases), "cases")
