"""Get the open inputs. Every function writes to CAT_DATA and skips what is already there, so a rebuild uses the frozen copies.
Usage: python fetch.py passes | overture | rgi | worldcover | licsar | zenodo
By hand: the Gorkha landslide map (https://doi.org/10.5066/F7DZ06F9), unpacked into roback/.
WorldPop was tried and left out: its server does not allow reading a part of a file. Optical scenes are read by optical.py."""
import io
import json
import os
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

K = os.environ.get("CAT_DATA", "./data/")
BOX = (255000, 3080000, 455000, 3180000)          # UTM 45N, the 200 x 100 km window
LL = (84.40, 27.75, 86.60, 28.80)                  # a lon/lat box that contains it
CMR = "https://cmr.earthdata.nasa.gov/search/"
S = requests.Session()
S.headers["User-Agent"] = "slope-catalogue-prototype"


def get(u, tries=5, **k):
    for i in range(tries):
        try:
            r = S.get(u, timeout=120, **k)
            r.raise_for_status()
            return r
        except Exception as e:
            err = e
            time.sleep(3 * 2 ** i)
    raise err


def passes():
    """Sentinel-1 SLC and NISAR products over the window since 1 May 2026, with the time each reached the ASF archive (CMR 'Insert')."""
    out = []
    cols = [("Sentinel-1", n) for n in ("SENTINEL-1A_SLC", "SENTINEL-1B_SLC", "SENTINEL-1C_SLC", "SENTINEL-1D_SLC")]
    j = get(CMR + "collections.json", params=dict(keyword="NISAR L2", page_size=50)).json()["feed"]["entry"]
    cols += [("NISAR", c["short_name"]) for c in j if re.match(r"NISAR_L2_(GOFF|GUNW|GSLC|GCOV)", c["short_name"])]
    for plat, sn in sorted(set(cols)):
        n, got = 1, 0
        while True:
            r = get(CMR + "granules.umm_json", params=dict(short_name=sn, bounding_box=",".join(map(str, LL)), temporal="2026-05-01T00:00:00Z,2026-12-24T00:00:00Z", page_size=1000, page_num=n)).json()
            for i in r["items"]:
                u = i["umm"]
                t = u["TemporalExtent"]["RangeDateTime"]
                a = {x["Name"]: x["Values"][0] for x in u.get("AdditionalAttributes", [])}
                pd_ = {p["Type"]: p["Date"] for p in u.get("ProviderDates", [])}
                g = u.get("SpatialExtent", {}).get("HorizontalSpatialDomain", {}).get("Geometry", {}).get("GPolygons", [])
                ring = [[round(p["Longitude"], 4), round(p["Latitude"], 4)] for p in g[0]["Boundary"]["Points"]] if g else None
                name = u["GranuleUR"]
                if plat == "NISAR":
                    m = re.search(r"_(\d{3})_([AD])_(\d{3})_", name)
                    trk, d = int(m[1]), m[2]
                else:
                    trk, d = int(float(a.get("PATH_NUMBER", a.get("TRACK_NUMBER", -1)))), a.get("ASCENDING_DESCENDING", "?")[0]
                out.append(dict(platform=plat, collection=sn, name=name, track=f"{trk}{d}", start=t["BeginningDateTime"], end=t["EndingDateTime"], insert=pd_.get("Insert"), ring=json.dumps(ring)))
            got += len(r["items"])
            if got >= r["hits"] or not r["items"]:
                break
            n += 1
        print(plat, sn, got, flush=True)
    pd.DataFrame(out).sort_values(["platform", "collection", "name"]).to_csv(K + "passes.csv", index=False)


def overture():
    """Buildings, places, divisions, roads, infrastructure and water inside the window from Overture Maps (ODbL; mainly OpenStreetMap)."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as fs
    REL = "2026-12-16.0"
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    f = fs.S3FileSystem(anonymous=True, region="us-west-2", **(dict(proxy_options=px) if px else {}))
    want = {"base/type=infrastructure": ["id", "subtype", "class", "names", "geometry", "bbox", "sources"],
            "base/type=water": ["id", "subtype", "class", "names", "geometry", "bbox", "sources"],
            "divisions/type=division": ["id", "subtype", "class", "names", "population", "geometry", "bbox", "sources"],
            "transportation/type=segment": ["id", "subtype", "class", "names", "geometry", "bbox", "sources"],
            "buildings/type=building": ["id", "class", "geometry", "bbox", "sources"]}
    for k, cols in want.items():
        p = K + "ov_" + k.split("=")[1] + ".parquet"
        if os.path.exists(p):
            continue
        t = time.time()
        d = ds.dataset(f"overturemaps-us-west-2/release/{REL}/theme={k}/", filesystem=f, format="parquet")
        b = pc.field("bbox")
        flt = (pc.field("bbox", "xmin") < LL[2]) & (pc.field("bbox", "xmax") > LL[0]) & (pc.field("bbox", "ymin") < LL[3]) & (pc.field("bbox", "ymax") > LL[1])
        a = d.to_table(columns=[c for c in cols if c in d.schema.names], filter=flt)
        a = a.sort_by("id")
        import pyarrow.parquet as pq
        pq.write_table(a, p)
        print(k, a.num_rows, round(time.time() - t), "s", flush=True)


def rgi():
    b = "https://cluster.klima.uni-bremen.de/~fmaussion/misc/rgi7_data/rgi70_official/"
    todo, hit = [b], []
    while todo and len(hit) < 5:
        u = todo.pop(0)
        for h in re.findall(r'href="([^"?]+)"', get(u).text):
            if h.startswith("/") or h.startswith(".."):
                continue
            if h.endswith("/") and len(u) < len(b) + 80:
                todo.append(u + h)
            if re.search(r"RGI2000-v7\.0-G-(15|14|13)_.*\.zip$", h):
                hit.append(u + h)
    print(hit)
    for u in hit:
        p = K + os.path.basename(u)
        if not os.path.exists(p):
            open(p, "wb").write(get(u).content)
        print(p, os.path.getsize(p) / 1e6)


def worldcover():
    """ESA WorldCover 2021 class shares on the 30 m grid: snow and ice, bare, vegetated, water."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import reproject, transform_bounds
    from rasterio.windows import from_bounds
    T = rasterio.transform.from_origin(BOX[0], BOX[3], 30, 30)
    H, W = (BOX[3] - BOX[1]) // 30, (BOX[2] - BOX[0]) // 30
    b = transform_bounds("EPSG:32645", "EPSG:4326", *BOX)
    out = np.zeros((4, H, W), "float32")
    u = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E084_Map.tif"
    with rasterio.open(u) as s:
        w = from_bounds(b[0] - .01, b[1] - .01, b[2] + .01, b[3] + .01, s.transform).round_offsets().round_lengths()
        a, t = s.read(1, window=w), s.window_transform(w)
    for i, cl in enumerate(([70], [60, 100], [10, 20, 30, 40, 50, 90, 95], [80])):
        reproject(np.isin(a, cl).astype("float32"), out[i], src_transform=t, src_crs="EPSG:4326", dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.average)
    np.save(K + "wc30.npy", (out * 200).round().astype("uint8"))
    print("snow/ice, bare, vegetated, water", out.mean((1, 2)))


def zenodo():
    """Meena 2026: NISAR offsets, zones and tables (CC BY 4.0), doi 10.5281/zenodo.22730419. Data only; its code is not run."""
    j = get("https://zenodo.org/api/records/22730419").json()
    f = j["files"][0]
    b = get(f["links"]["self"]).content
    import hashlib
    assert hashlib.md5(b).hexdigest() == f["checksum"].split(":")[1], "checksum differs"
    z = zipfile.ZipFile(io.BytesIO(b))
    for n in z.namelist():
        if n.startswith(("fields/", "inventory/", "rasters/", "tables/")) or n in ("LICENSE.txt", "MANIFEST.json"):
            z.extract(n, K + "meena")


def licsar():
    """How often each ~100 m pixel stays coherent (>= 0.25) in open COMET LiCSAR pairs of <= 24 days, June to November 2017-2024.
    Up to 64 pairs per frame, spread evenly in time. Used only to estimate where the InSAR search could measure anything."""
    import rasterio
    from rasterio.windows import from_bounds
    B = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/"
    for frame in ("121D_06267_131313", "019D_06217_131313", "085A_06253_131313"):
        out = K + f"cc_{frame[:4]}.npz"
        if os.path.exists(out):
            continue
        f = f"{B}{int(frame[:3])}/{frame}/interferograms/"
        lst = get(f).text
        if not frame.startswith("121D"):   # the JASMIN server refused frame 019D (403); CEDA holds the official open copy
            f = f"https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/{int(frame[:3])}/{frame}/"
            lst = get(f"https://data.ceda.ac.uk/neodc/comet/data/licsar_products/{int(frame[:3])}/{frame}?json").text
        prs = sorted(set(re.findall(r"20\d{6}_20\d{6}", lst)))
        ok = []
        for q in prs:
            a, b = pd.Timestamp(q[:8]), pd.Timestamp(q[9:])
            if (b - a).days <= 24 and 6 <= a.month and b.month <= 11 and a.year == b.year and 2017 <= a.year <= 2024:
                ok.append(q)
        sel = [ok[i] for i in np.unique(np.linspace(0, len(ok) - 1, 64).round().astype(int))]
        print(frame, len(prs), "pairs listed,", len(ok), "eligible,", len(sel), "read", flush=True)

        def rd(q):
            for i in range(5):
                try:
                    with rasterio.open(f"/vsicurl/{f}{q}/{q}.geo.cc.tif") as s:
                        w = from_bounds(*LL, s.transform).round_offsets().round_lengths()
                        return s.read(1, window=w, boundless=True, fill_value=0), s.window_transform(w)
                except Exception as e:
                    err = e
                    if "403" in repr(e) or "404" in repr(e):
                        break
                    time.sleep(3 * 2 ** i)
            print("FAIL", q, repr(err)[:100], flush=True)
            return None
        with ThreadPoolExecutor(5) as ex:
            R = [r for r in ex.map(rd, sel) if r is not None]
        a = np.stack([r[0] for r in R])
        good, val = (a >= 0.25 * 255).sum(0), (a > 0).sum(0)
        np.savez_compressed(out, good=good.astype("uint8"), valid=val.astype("uint8"), n=len(R), T=np.array(R[0][1])[:6], pairs=sel)
        print(frame, a.shape, "read", len(R), "mean share", (good / len(R)).mean(), flush=True)


if __name__ == "__main__":
    os.makedirs(K, exist_ok=True)
    globals()[sys.argv[1]]()
