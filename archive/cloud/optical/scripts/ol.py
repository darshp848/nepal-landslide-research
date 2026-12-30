"""Shared helpers for the optical track (cloud version): catalogue, windowed reads, grids, DEM, masks."""
import json, os, time, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np, rasterio, requests
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds
from shapely.geometry import shape
from shapely.ops import transform as stf

PACKET = os.environ.get("PACKET", "./work/packet")
DATA = os.environ.get("OPT_DATA", "/root/claude-science-work/claude-042486f3/.cache/optical")
OUT = os.environ.get("OPT_OUT", "./work/results")
os.makedirs(DATA, exist_ok=True); os.makedirs(OUT, exist_ok=True)
API = "https://earth-search.aws.element84.com/v1/search"
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_TIMEOUT="60",
           GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2", VSI_CACHE="FALSE", GDAL_CACHEMAX=256,
           GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")
if os.environ.get("CURL_CA_BUNDLE"): ENV.update(CURL_CA_BUNDLE=os.environ["CURL_CA_BUNDLE"], GDAL_CURL_CA_BUNDLE=os.environ["CURL_CA_BUNDLE"])   # proxy certificate, verification stays on
FACE = (352600, 3128600, 356800, 3131400)    # face and upper valley
WIDE = (347000, 3123000, 363000, 3136000)    # tracking window with controls
TO_UTM = Transformer.from_crs(4326, 32645, always_xy=True)
NPAR = 6                                     # parallel requests per host (brief's limit)


def catalogue(refresh=False):
    path = f"{DATA}/s2_catalogue.json"
    if os.path.exists(path) and not refresh:
        return json.load(open(path))
    def year(y):
        body = {"collections": ["sentinel-2-l2a"], "datetime": f"{y}-01-01T00:00:00Z/{y}-12-31T23:59:59Z", "limit": 100,
                "query": {"grid:code": {"eq": "MGRS-45RUM"}}, "sortby": [{"field": "properties.datetime", "direction": "asc"}]}
        out = []
        while True:
            for k in range(5):
                r = requests.post(API, json=body, timeout=60)
                if r.ok: break
                time.sleep(3 * 2 ** k)
            r.raise_for_status(); j = r.json(); out += j["features"]
            nxt = [k for k in j.get("links", []) if k["rel"] == "next"]
            if not nxt or not j["features"]: return out
            body = nxt[0].get("body", body)
    with ThreadPoolExecutor(3) as ex:
        feats = [f for ys in ex.map(year, range(2015, 2027)) for f in ys]
    rows = []
    for f in feats:
        p = f["properties"]
        rows.append(dict(id=f["id"], t=p["datetime"], cloud=p.get("eo:cloud_cover"), plat=p.get("platform"),
                         baseline=p.get("s2:processing_baseline"), off=p.get("earthsearch:boa_offset_applied"),
                         sunaz=p.get("view:sun_azimuth"), sunel=p.get("view:sun_elevation"), product=p.get("s2:product_uri"),
                         nodata=p.get("s2:nodata_pixel_percentage"),
                         href={b: f["assets"][b]["href"] for b in ("red", "green", "blue", "nir", "swir16", "scl") if b in f["assets"]}))
    rows.sort(key=lambda r: r["t"]); json.dump(rows, open(path, "w"))
    return rows


PC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"


def pc_search(collection, start, end, query=None, limit=100):
    body = {"collections": [collection], "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "limit": limit,
            "intersects": {"type": "Point", "coordinates": [85.5251, 28.2884]}}
    if query: body["query"] = query
    for k in range(6):
        r = requests.post(PC, json=body, timeout=90)
        if r.ok: return r.json()["features"]
        time.sleep(3 * 2 ** k)
    print("PC search failed", start, r.status_code); return []


def pc_rows():
    """2015-2016 Sentinel-2 scenes, which only Planetary Computer holds as L2A (unsigned hrefs)."""
    path = f"{DATA}/pc_catalogue.json"
    if os.path.exists(path): return json.load(open(path))
    B = dict(red="B04", green="B03", blue="B02", nir="B08", swir16="B11", scl="SCL")
    rows = []
    for f in pc_search("sentinel-2-l2a", "2015-07-01", "2016-12-31"):
        p = f["properties"]
        if "T45RUM" not in f["id"]: continue
        rows.append(dict(id=f["id"], t=p["datetime"], cloud=p["eo:cloud_cover"], plat=p["platform"].lower(), baseline=p.get("s2:processing_baseline"),
                         off=False, sunaz=p.get("s2:mean_solar_azimuth"), sunel=90 - p.get("s2:mean_solar_zenith", 0), product=f["id"],
                         nodata=p.get("s2:nodata_pixel_percentage"), href={k: f["assets"][v]["href"] for k, v in B.items()}))
    rows.sort(key=lambda r: r["t"]); json.dump(rows, open(path, "w")); return rows


def orbit(row):
    u = row["product"] or ""; i = u.find("_R")
    return int(u[i + 2:i + 5]) if i > 0 else None


def unique_rows():
    """One row per acquisition (date + satellite), newest processing baseline."""
    best = {}
    for r in pc_rows() + catalogue():
        k = (r["t"][:10], r["plat"])
        if k not in best or (r["baseline"] or "") > (best[k]["baseline"] or ""): best[k] = r
    return sorted(best.values(), key=lambda r: r["t"])


def grid(b, res=10):
    return from_origin(b[0], b[3], res, res), (int((b[3] - b[1]) / res), int((b[2] - b[0]) / res))


def read(href, b, res=10, resampling=Resampling.nearest):
    for k in range(5):
        try:
            if "blob.core.windows.net" in href and "?" not in href:
                import planetary_computer as pc
                href = pc.sign_url(href)
            with rasterio.Env(**ENV), rasterio.open(href) as d:
                return d.read(1, window=from_bounds(*b, d.transform), out_shape=grid(b, res)[1], boundless=True, fill_value=0, resampling=resampling)
        except Exception as e:
            err = str(e)[:90]; time.sleep(2 * 2 ** k)
    print("read fail", href[-60:], err, flush=True)
    return None


def pmap(f, items, n=NPAR):
    with ThreadPoolExecutor(n) as ex: return list(ex.map(f, items))


def dem_on(b, res=10):
    path = f"{DATA}/dem_{b[0]}_{b[3]}_{b[2]}_{res}.npy"
    if os.path.exists(path): return np.load(path)
    T, sh = grid(b, res); out = np.full(sh, np.nan, "f4")
    for lon in (84, 85):                    # tiles used by the window
        name = f"Copernicus_DSM_COG_10_N28_00_E{lon:03d}_00_DEM"
        with rasterio.Env(**ENV), rasterio.open(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif") as d:
            o = np.full(sh, np.nan, "f4")
            reproject(rasterio.band(d, 1), o, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.bilinear, dst_nodata=np.nan)
        out = np.where(np.isfinite(o), o, out)
    np.save(path, out); return out


def slope_aspect(dem, res, s=1):
    from scipy import ndimage as ndi
    gy, gx = np.gradient(ndi.gaussian_filter(dem, s), res)
    return np.degrees(np.arctan(np.hypot(gx, gy))), np.degrees(np.arctan2(-gx, gy)) % 360   # aspect: downslope azimuth, 0 = N


def zones(name="source_refined.geojson"):
    return {f["properties"].get("zone", "source"): stf(TO_UTM.transform, shape(f["geometry"])) for f in json.load(open(f"{PACKET}/{name}"))["features"]}


def mask(geom, b, res):
    T, sh = grid(b, res); return rasterize([geom], sh, transform=T).astype(bool)


def rgb(r, g, b, top=6000, gamma=0.6):
    return np.clip(np.dstack([r, g, b]).astype("f4") / top, 0, 1) ** gamma
