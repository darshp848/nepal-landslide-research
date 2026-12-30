"""DEM mosaic, Sentinel-1 geolocation grids, NISAR footprints, Sentinel-1 RTC scene list."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import planetary_computer as pc
import rasterio
import requests
from rasterio.enums import Resampling
from rasterio.warp import reproject

D = os.environ.get("RADAR_DATA", "./data/")
os.makedirs(D, exist_ok=True)
PC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
S = requests.Session()
# analysis box in UTM 45N: 200 x 100 km centred on the source, plus 15 km margin for shadow/layover rays
BOX = (255000, 3080000, 455000, 3180000)
M = 15000


def dem():
    x0, y0, x1, y1 = BOX[0] - M, BOX[1] - M, BOX[2] + M, BOX[3] + M
    w, h = (x1 - x0) // 30, (y1 - y0) // 30
    T = rasterio.transform.from_origin(x0, y1, 30, 30)
    out = np.full((h, w), np.nan, "float32")
    for la in (27, 28):
        for lo in (84, 85, 86):
            n = f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM"
            with rasterio.open(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif") as s:
                a = s.read(1).astype("float32")
                t = np.full_like(out, np.nan)
                reproject(a, t, src_transform=s.transform, src_crs=s.crs, dst_transform=T, dst_crs="EPSG:32645",
                          resampling=Resampling.bilinear, dst_nodata=np.nan)
                out = np.where(np.isnan(out), t, out)
    print("dem", out.shape, np.isnan(out).mean(), np.nanmin(out), np.nanmax(out))
    # seams between tiles leave thin NaN lines with bilinear edges: fill from neighbours
    from rasterio.fill import fillnodata
    out = fillnodata(out, mask=~np.isnan(out), max_search_distance=5)
    with rasterio.open(D + "dem30.tif", "w", driver="GTiff", height=h, width=w, count=1, dtype="float32",
                       crs="EPSG:32645", transform=T, compress="deflate", predictor=3, tiled=True) as d:
        d.write(out, 1)


def search(coll, bbox, dt, query=None):
    body = {"collections": [coll], "bbox": bbox, "datetime": dt, "limit": 250}
    if query:
        body["query"] = query
    r = S.post(PC, json=body, timeout=90)
    r.raise_for_status()
    j = r.json()
    f = j["features"]
    while True:
        nx = [l for l in j.get("links", []) if l["rel"] == "next"]
        if not nx:
            return f
        r = S.post(nx[0]["href"], json=nx[0].get("body", body), timeout=90)
        r.raise_for_status()
        j = r.json()
        f += j["features"]


def s1grid():
    f = search("sentinel-1-grd", [84.3, 27.7, 86.7, 28.9], "2026-07-20T00:00:00Z/2026-08-26T00:00:00Z")
    out = []
    seen = set()
    for x in sorted(f, key=lambda x: x["properties"]["datetime"]):
        p = x["properties"]
        o = p["sat:relative_orbit"]
        key = (o, round(x["bbox"][1], 1))
        print(x["id"], o, p["sat:orbit_state"], [round(b, 2) for b in x["bbox"]])
        if key in seen:
            continue
        seen.add(key)
        a = [k for k in x["assets"] if k.startswith("schema-product")]
        # the STAC asset points at the RFI annotation; the product annotation sits beside it
        r = S.get(pc.sign(x["assets"][a[0]]["href"].replace("/rfi/rfi-iw", "/iw")), timeout=90)
        root = ET.fromstring(r.content)
        hd = float(root.find(".//platformHeading").text)
        pts = [[float(g.find(k).text) for k in ("latitude", "longitude", "incidenceAngle", "elevationAngle")]
               for g in root.iter("geolocationGridPoint")]
        out.append(dict(orbit=o, dir=p["sat:orbit_state"], id=x["id"], heading=hd, pts=pts, geom=x["geometry"]))
    json.dump(out, open(D + "s1_grids.json", "w"))
    for g in out:
        a = np.array(g["pts"])
        print(g["orbit"], g["dir"], g["heading"], "inc", a[:, 2].min(), a[:, 2].max(), "lat", a[:, 0].min(), a[:, 0].max())


def nisar():
    r = S.get("https://api.daac.asf.alaska.edu/services/search/param", params=dict(
        dataset="NISAR", processingLevel="GCOV", output="geojson", maxResults=400,
        intersectsWith="POLYGON((84.4 27.8,86.6 27.8,86.6 28.8,84.4 28.8,84.4 27.8))"), timeout=120)
    fs = r.json()["features"]
    out = {}
    for x in fs:
        p = x["properties"]
        out[f"{p['pathNumber']}_{p['flightDirection'][0]}_{p.get('frameNumber')}_" + p["sceneName"].split("_")[6 if "UR" not in p["sceneName"] else 6]] = dict(
            geom=x["geometry"]["coordinates"], t=p["startTime"], name=p["sceneName"])
    json.dump(out, open(D + "nisar_footprints.json", "w"))
    print(len(fs))
    for k, v in out.items():
        print(k, v["t"], v["name"], [[round(c, 2) for c in q] for q in v["geom"][0]])


def rtc():
    items = []
    yrs = list(range(2015, 2027))
    with ThreadPoolExecutor(6) as ex:
        for f in ex.map(lambda y: search("sentinel-1-rtc", [85.30, 28.13, 85.75, 28.45], f"{y}-01-01T00:00:00Z/{y}-12-31T23:59:59Z"), yrs):
            items += f
    out = [dict(id=x["id"], t=x["properties"]["datetime"], orbit=x["properties"]["sat:relative_orbit"],
                dir=x["properties"]["sat:orbit_state"], plat=x["properties"]["platform"], bbox=x["bbox"], geom=x["geometry"],
                epsg=x["properties"].get("proj:epsg") or x["properties"].get("proj:code"),
                vv=x["assets"].get("vv", {}).get("href"), vh=x["assets"].get("vh", {}).get("href")) for x in items]
    json.dump(out, open(D + "rtc_items.json", "w"))
    import collections
    c = collections.Counter((o["orbit"], o["dir"], o["t"][:4], o["plat"][-1]) for o in out)
    print(len(out))
    for k in sorted(c):
        print(k, c[k], end="; ")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
