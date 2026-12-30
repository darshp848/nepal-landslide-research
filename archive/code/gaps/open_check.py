"""Which old images and height maps are open without a login? Metadata only, a few small requests."""
import collections, json, sys, urllib.parse, urllib.request

LON, LAT = 85.527, 28.288


def get(url, body=None, t=40):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=t).read()


def attempt(name, fn):
    try:
        print(f"[{name}]", fn(), flush=True)
    except Exception as e:
        print(f"[{name}] FAILED {type(e).__name__}: {str(e)[:140]}", flush=True)


PC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"


def pc(coll, start, end, cloud=None):
    body = {"collections": [coll], "intersects": {"type": "Point", "coordinates": [LON, LAT]},
            "datetime": f"{start}/{end}", "limit": 250}
    if cloud is not None:
        body["query"] = {"eo:cloud_cover": {"lt": cloud}}
    f = json.loads(get(PC, body))["features"]
    yr = collections.Counter((x["properties"].get("datetime") or x["properties"].get("start_datetime"))[:4] for x in f)
    pf = collections.Counter(x["properties"].get("platform") for x in f)
    return len(f), dict(sorted(yr.items())), dict(pf), sorted(f[0]["assets"])[:14] if f else ""


def gcs(sensor, path, row):
    u = ("https://storage.googleapis.com/storage/v1/b/gcp-public-data-landsat/o?maxResults=1000&delimiter=/&prefix="
         + urllib.parse.quote(f"{sensor}/01/{path:03d}/{row:03d}/", safe=""))
    p = json.loads(get(u)).get("prefixes", [])
    yr = collections.Counter(x.rstrip("/").split("/")[-1].split("_")[3][:4] for x in p)
    return len(p), dict(sorted(yr.items()))


def s3(bucket, prefix, region="us-west-2"):
    x = get(f"https://{bucket}.s3.{region}.amazonaws.com/?list-type=2&delimiter=/&max-keys=20&prefix={prefix}").decode()
    import re
    return re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:9]


attempt("Landsat C2 L2 1984-1999, cloud<20", lambda: pc("landsat-c2-l2", "1984-01-01", "1999-12-31", 20))
attempt("Landsat C2 L2 2000-2012, cloud<20", lambda: pc("landsat-c2-l2", "2000-01-01", "2012-12-31", 20))
attempt("Landsat MSS C2 L1 1972-1995, cloud<30", lambda: pc("landsat-c2-l1", "1972-01-01", "1995-12-31", 30))
for s in ("LT05", "LE07", "LC08"):
    for r in (40, 41):
        attempt(f"Google bucket {s} 141/{r}", lambda s=s, r=r: gcs(s, 141, r))
attempt("NASADEM (Feb 2000)", lambda: pc("nasadem", "1999-01-01", "2030-01-01"))
attempt("ALOS AW3D30 (2006-2011)", lambda: pc("alos-dem", "1999-01-01", "2030-01-01"))
attempt("Copernicus 30 m", lambda: pc("cop-dem-glo-30", "1999-01-01", "2030-01-01"))
attempt("ArcticDEM strips on AWS", lambda: s3("pgc-opendata-dems", "arcticdem/strips/s2s041/2m/"))


def arctic(lon, lat):
    b = {"collections": ["arcticdem-strips-s2s041-2m"], "intersects": {"type": "Point", "coordinates": [lon, lat]}, "limit": 200}
    f = json.loads(get("https://stac.pgc.umn.edu/api/v1/search", b))["features"]
    return len(f), sorted((x["properties"].get("datetime") or x["properties"].get("start_datetime"))[:10] for x in f)[:30]


attempt("ArcticDEM strips, Dickson Fjord", lambda: arctic(-26.95, 72.83))
attempt("ArcticDEM strips, Lamplugh, Glacier Bay", lambda: arctic(-136.92, 58.78))
attempt("ArcticDEM strips, Taan Fiord", lambda: arctic(-141.19, 60.18))
sys.exit(0)
