"""Look for more dated failures with published outlines (metadata only, no radar images): counts in the USGS inventories under looser limits, and the ESEC list."""
import json
import os
import sys

import geopandas as gpd
import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

O = "./data/s1slc/coh/outlines"
g = gpd.read_file(f"zip://{O}/usgs_pws/RockAvalanches.zip!RockAvalanches/RockAvalanches.shp")
g["days"] = (g.Earliest_O - g.Latest_Abs).dt.days
q = g[(g.Image_Year >= 2017) & (g.Affected_A >= .20)]
for a in (.2, .25, .3, .4):
    for d in (8, 12, 16):
        print("pws area >=", a, "days <=", d, ((q.Affected_A >= a) & ((q.days <= d) | q.Date_of_Ev.notna())).sum())
s = gpd.read_file(f"zip://{O}/usgs_stelias/StEliasRockAvalanches.zip!StEliasRockAvalanches/StEliasRockAvalanches.shp")
s = s[(s.ImageYear >= 2017) & (s.Area >= .2)]
print(s[["RA", "Area", "EventDate"]].sort_values("Area").to_string())
f = f"{O}/esec/events.json"
if not os.path.exists(f):
    with net_slot():
        r = requests.get("https://ds.iris.edu/app/products/portal/catalog/esec/events.json", headers={"User-Agent": "python-requests"}, timeout=60)
    print(r.status_code, r.headers.get("content-type"), len(r.content))
    if r.ok and "json" in r.headers.get("content-type", ""):
        open(f, "wb").write(r.content)
if os.path.exists(f):
    d = json.load(open(f, encoding="utf8"))
    e = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
    print(len(e), json.dumps(e[0])[:1500])
