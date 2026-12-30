"""Amendment 1, second part: polygons published elsewhere for failures of at least 1 million m3 that the USGS catalogue lists without one. Files and names only; adds nothing by itself."""
import io
import json
import os
import re
import sys
import zipfile

import geopandas as gpd
import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

O = "./data/s1slc/coh/outlines"
H = {"User-Agent": "python-requests"}


def get(u, **p):
    with net_slot():
        return requests.get(u, params=p, headers=H, timeout=120)


ev = json.load(open(f"{O}/esec/events.json", encoding="utf8"))
have = set(gpd.read_file(f"zip://{O}/esec/gis.zip!GIS_shapefiles/event_outlines/event_outlines_WGS84.shp").query("Name in ('Area_source', 'Area_source_best')").Event_id)
print("natural failures of 1 Mm3 or more since 2017 without a source polygon in the release:")
for k, v in sorted(ev.items(), key=lambda t: t[1]["starttime"]):
    if v["starttime"] >= "2017" and max(v["volume"] or 0, v["volumeHigh"] or 0) >= 1e6 and int(k) not in have:
        print("  ", k, v["starttime"][:15], v["name"].encode("ascii", "ignore").decode(), "|", v["type"], "|", v["volume"], "|", v["latitude"], v["longitude"])
if not os.path.exists(f"{O}/peters.zip"):
    r = get("https://doi.org/10.5066/P13WIS6X")
    i = r.url.rstrip("/").split("/")[-1].split("?")[0]
    d = get(f"https://www.sciencebase.gov/catalog/item/{i}", format="json").json()
    print(d.get("title"), [(f["name"], f.get("size")) for f in d.get("files", [])])
    f = next((f for f in d.get("files", []) if "source" in f["name"]), None)
    if f and f.get("size", 0) < 60e6:
        q = get(f["url"])
        print(q.status_code, len(q.content))
        if q.content[:2] == b"PK":
            open(f"{O}/peters.zip", "wb").write(q.content)
if os.path.exists(f"{O}/peters.zip"):
    z = zipfile.ZipFile(f"{O}/peters.zip")
    print(z.namelist())
    for n in z.namelist():
        if n.endswith(".shp") and "__MACOSX" not in n:
            g = gpd.read_file(f"zip://{O}/peters.zip!{n}")
            print(n, g.crs, list(g.columns), g.drop(columns="geometry").to_string()[:800], g.to_crs(32605).area.round().tolist())
for q in ("Fagraskogarfjall", "Hitardalur landslide", "Mataian landslide", "Matai'an landslide", "Pedersen Lagoon landslide", "Sikkim South Lhonak landslide", "Assapaat landslide"):
    r = get("https://zenodo.org/api/records", q=q, size=6)
    for h in (r.json().get("hits", {}).get("hits", []) if r.ok else []):
        print(q, "| zenodo", h["id"], h["metadata"]["title"][:100].encode("ascii", "ignore").decode(), "|", [x["key"] for x in h.get("files", [])][:6])
