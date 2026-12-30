"""GLO-30 crops (open AWS copy) around candidate scars, 20 m UTM, plus one USGS public-domain figure. Used only to place published outlines."""
import math
import pathlib
import sys

import numpy as np
import rasterio
import requests
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

C = pathlib.Path("./data/s1slc/coh")
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="40", GDAL_HTTP_MAX_RETRY="3")
SITES = dict(dickson=(72.81, -26.95), karrat=(71.6433, -52.3367), tracyarm=(57.85, -133.07), chamoli=(30.375, 79.732), chamar=(28.5336, 84.9345), sedongpu=(29.825, 94.953),
             xinmo=(32.078, 103.660), brienz=(46.672, 9.592), cengalo=(46.2988, 9.604), blatten=(46.394, 7.83), elliot=(50.96, -124.61))


def epsg(lat, lon):
    return (32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1


def crop(lat, lon, half=5000, px=20.0):
    e = epsg(lat, lon)
    x, y = Transformer.from_crs(4326, e, always_xy=True).transform(lon, lat)
    x0, y1 = round((x - half) / px) * px, round((y + half) / px) * px
    n = int(2 * half / px)
    tr = from_origin(x0, y1, px, px)
    inv = Transformer.from_crs(e, 4326, always_xy=True)
    lo, la = inv.transform(np.array([x0, x0, x0 + n * px, x0 + n * px, x]), np.array([y1, y1 - n * px, y1, y1 - n * px, y]))
    out = np.full((n, n), np.nan, "f4")
    for a in range(math.floor(la.min()), math.floor(la.max()) + 1):
        for b in range(math.floor(lo.min()), math.floor(lo.max()) + 1):
            nm = f"Copernicus_DSM_COG_10_{'N' if a >= 0 else 'S'}{abs(a):02d}_00_{'E' if b >= 0 else 'W'}{abs(b):03d}_00_DEM"
            try:
                with net_slot(), rasterio.Env(**ENV), rasterio.open(f"https://copernicus-dem-30m.s3.amazonaws.com/{nm}/{nm}.tif") as s, \
                        WarpedVRT(s, crs=f"EPSG:{e}", transform=tr, width=n, height=n, resampling=rasterio.enums.Resampling.bilinear, src_nodata=None, nodata=-9999) as v:
                    z = v.read(1)
                out = np.where(z > -9000, z, out)
            except rasterio.errors.RasterioIOError as ex:
                print("   no tile", nm, str(ex)[:80])
    return e, tr, out


if __name__ == "__main__":
    (C / "dem").mkdir(parents=True, exist_ok=True)
    for k, (la, lo) in SITES.items():
        f = C / "dem" / f"{k}.tif"
        if f.exists():
            continue
        e, tr, z = crop(la, lo)
        with rasterio.open(f, "w", driver="GTiff", width=z.shape[1], height=z.shape[0], count=1, dtype="float32", crs=f"EPSG:{e}", transform=tr, compress="deflate") as d:
            d.write(z, 1)
        print(k, e, np.nanmin(z), np.nanmax(z), "missing", round(float(np.isnan(z).mean()), 3), flush=True)
    p = C / "pages" / "tracy_usgs.png"
    if not p.exists():
        with net_slot():
            r = requests.get("https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/images/TracyArm_SourceArea_v4_081525-01-highres.png", timeout=90)
        p.write_bytes(r.content)
        print("usgs figure", r.status_code, len(r.content))
