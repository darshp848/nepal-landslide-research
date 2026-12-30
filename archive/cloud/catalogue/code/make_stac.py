"""Write a small STAC 1.1 collection with one item for this version, so that the catalogue can be found and its passes listed by standard tools.
Usage: python make_stac.py [catalogue folder]"""
import hashlib
import json
import os
import sys

import pandas as pd

import build as B

F = sys.argv[1] if len(sys.argv) > 1 else "../"
os.makedirs(F + "stac", exist_ok=True)
u = pd.read_csv(F + "units.csv", low_memory=False)
o = pd.read_csv(F + "observations.csv", low_memory=False)
bb = [round(float(v), 4) for v in (u.lon.min(), u.lat.min(), u.lon.max(), u.lat.max())]
t0, t1 = o.start.min() + "T00:00:00Z", u.last_seen.max() + "T23:59:59Z"
D = "Research prototype. For each high slope: what open radar can see, what was measured, and what is unknown. Not a hazard map and not a warning."
A = {"units": ("slope_catalogue.gpkg", "application/geopackage+sqlite3", "All tables, with unit outlines"), "units_csv": ("units.csv", "text/csv", "One row per slope unit"), "observations_csv": ("observations.csv", "text/csv", "One row per measurement"),
     "observability_csv": ("observability.csv", "text/csv", "One row per unit and satellite pass"), "sources_csv": ("sources.csv", "text/csv", "Sources, licences and publication dates"), "schema": ("catalogue_schema.json", "application/schema+json", "JSON Schema of every table")}
as_ = {k: {"href": "../" + f, "type": m, "title": t, "roles": ["metadata"] if k == "schema" else ["data"], "file:checksum": "1220" + hashlib.sha256(open(F + f, "rb").read()).hexdigest(), "file:size": os.path.getsize(F + f)} for k, (f, m, t) in A.items()}
x0, y0, x1, y1 = bb
EXT = "https://stac-extensions.github.io/file/v2.1.0/schema.json"
item = {"type": "Feature", "stac_version": "1.1.0", "stac_extensions": [EXT], "id": "slope-units-v" + B.VERSION, "collection": "slope-units-prototype", "bbox": bb,
        "geometry": {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]},
        "properties": {"datetime": None, "start_datetime": t0, "end_datetime": t1, "title": "Slope units, version " + B.VERSION, "description": D, "license": "other", "platform": "sentinel-1, nisar", "version": B.VERSION, "status_as_of": B.AS_OF},
        "links": [{"rel": "collection", "href": "./collection.json", "type": "application/json"}, {"rel": "parent", "href": "./collection.json", "type": "application/json"}, {"rel": "root", "href": "./collection.json", "type": "application/json"}], "assets": as_}
coll = {"type": "Collection", "stac_version": "1.1.0", "id": "slope-units-prototype", "title": "Known and unknown high slopes, central Himalaya (prototype)", "description": D, "license": "other", "keywords": ["landslides", "observability", "SAR", "Himalaya"],
        "extent": {"spatial": {"bbox": [bb]}, "temporal": {"interval": [[t0, t1]]}},
        "links": [{"rel": "root", "href": "./collection.json", "type": "application/json"}, {"rel": "item", "href": "./item.json", "type": "application/geo+json"}, {"rel": "license", "href": "https://opendatacommons.org/licenses/odbl/1-0/", "title": "ODbL 1.0 for the exposure fields; every source's own licence is in sources.csv"}]}
json.dump(item, open(F + "stac/item.json", "w"), indent=1)
json.dump(coll, open(F + "stac/collection.json", "w"), indent=1)
print(bb, t0, t1)
