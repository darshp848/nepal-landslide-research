"""USGS release 10.5066/P90VGCSK (ESEC, public domain): polygons of seismically recorded slope failures. No login. Outlines and times only, no radar images."""
import json
import os
import sys

import geopandas as gpd
import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

O = "./data/s1slc/coh/outlines/esec"
H = {"User-Agent": "python-requests"}
z = f"{O}/gis.zip"
if not os.path.exists(z):
    with net_slot():
        r = requests.get("https://doi.org/10.5066/P90VGCSK", headers=H, timeout=60)
    print("the DOI leads to", r.url)
    for i in (r.url.rstrip("/").split("/")[-1].split("?")[0],):
        with net_slot():
            r = requests.get(f"https://www.sciencebase.gov/catalog/item/{i}", params={"format": "json"}, headers=H, timeout=60)
        print(i, r.status_code)
        if not r.ok:
            continue
        d = r.json()
        print(d.get("title"), "|", [(f["name"], f.get("size")) for f in d.get("files", [])])
        f = next((f for f in d.get("files", []) if "shape" in f["name"].lower() or "gis" in f["name"].lower()), None)
        if f:
            with net_slot():
                q = requests.get(f["url"], headers=H, timeout=120)
            print(q.status_code, len(q.content), q.headers.get("content-type"))
            if q.ok and q.content[:2] == b"PK":
                open(z, "wb").write(q.content)
                break
if os.path.exists(z):
    import zipfile
    n = [x for x in zipfile.ZipFile(z).namelist() if x.endswith(".shp")]
    print(n)
    ev = json.load(open(f"{O}/events.json", encoding="utf8"))
    for s in n:
        g = gpd.read_file(f"zip://{z}!{s}")
        print(s, len(g), g.crs, list(g.columns), g.geom_type.unique())
        if "Polygon" in " ".join(g.geom_type.unique()):
            g["km2"] = g.to_crs(3857).area
            print(g.drop(columns="geometry").tail(40).to_string()[:6000])
