import csv
import io
import tifffile
import json
import sys
from datetime import date

import numpy as np
import rasterio
import requests
from pyproj import Transformer
from rasterio.features import geometry_mask, geometry_window
from shapely import wkt
from shapely.geometry import shape
from shapely.ops import transform

dates = """20251128 20251210 20251222 20260103 20260115 20260127
20260208 20260220 20260304 20260316 20260328 20260409 20260421
20260527 20260608 20260615 20260620 20260702 20260812 20260908
20261006 20261018 20261030 20261123 20261217""".split()
project = Transformer.from_crs(4326, 32645, always_xy=True)
sites = {}
with open("sites.json") as source:
    for site in json.load(source):
        poly = transform(project.transform, wkt.loads(site["outline_wkt"]))
        sites[site["patch_id"]] = (poly, poly.buffer(480), poly.buffer(160))

http = requests.Session()
url = "https://earth-search.aws.element84.com/v1/search"
params = dict(collections=["sentinel-2-l2a"], bbox=[85.05, 28.69, 85.17, 28.73],
              limit=100, datetime="2025-11-24T00:00:00Z/2026-12-20T23:59:59Z")
used = 0


def fetch(url, **options):
    global used
    with http.request("POST" if "json" in options else "GET", url,
                      stream=True, timeout=15, **options) as response:
        response.raise_for_status()
        if "headers" in options and response.status_code != 206:
            raise ValueError(f"Expected 206, got {response.status_code}")
        size = int(response.headers["Content-Length"])
        if used + size > 200_000_000:
            raise ValueError("Transfer limit")
        used += size
        return response.content, response.headers


def catalog():
    body, _ = fetch(url, json=params)
    while True:
        page = json.loads(body)
        for item in page["features"]:
            props = item["properties"]
            day = date.fromisoformat(props["datetime"][:10])
            footprint = transform(project.transform, shape(item["geometry"]))
            for key, (_, outer, _) in sites.items():
                if footprint.covers(outer):
                    yield key, day, props.get("eo:cloud_cover", 101), item
        link = next((l for l in page["links"] if l["rel"] == "next"), None)
        if not link:
            break
        body, _ = fetch(link["href"], json=link["body"])


def read_range(href, start, end):
    data, headers = fetch(href, headers={"Range": f"bytes={start}-{end}"})
    span, total = headers["Content-Range"].split("/")
    if span != f"bytes {start}-{end}" or len(data) != end - start + 1:
        raise ValueError("Invalid range")
    return data, int(total)


def measure(item, keys):
    href = item["assets"]["scl"]["href"]
    header, size = read_range(href, 0, 16383)
    with tifffile.TiffFile(io.BytesIO(header)) as tif:
        page = tif.pages[0]
        assert page.is_tiled and page.tilewidth == page.tilelength == 512
        offsets, counts = page.dataoffsets, page.databytecounts
    assert min(offsets) >= len(header)
    with rasterio.io.MemoryFile() as memory:
        memory.write(header)
        memory.seek(size - 1)
        memory.write(b"\0")
        with memory.open() as ds:
            assert ds.crs.to_epsg() == 32645 and ds.res == (20, 20)
            assert ds.transform.a == 20 and ds.transform.e == -20
            assert ds.width == ds.height == 5490
            windows = {k: geometry_window(ds, [sites[k][1]], boundless=True) for k in keys}
            tiles = set()
            for win in windows.values():
                (top, bottom), (left, right) = win.toranges()
                assert 0 <= top < bottom <= ds.height and 0 <= left < right <= ds.width
                for row in range(top // 512, (bottom - 1) // 512 + 1):
                    for col in range(left // 512, (right - 1) // 512 + 1):
                        tiles.add(row * 11 + col)
        for tile in sorted(tiles):
            start = offsets[tile]
            data, total = read_range(href, start, start + counts[tile] - 1)
            assert total == size
            memory.seek(start)
            memory.write(data)
        with memory.open() as ds:
            for key, win in windows.items():
                values = ds.read(1, window=win)
                masks = [geometry_mask([g], values.shape, ds.window_transform(win), invert=True)
                         for g in sites[key]]
                inside, outer, inner = masks
                patch = values[inside]
                ring = values[outer & ~inner]
                groups = [[11], [8, 9, 10], [2, 3], [4, 5]]
                result = [100 * np.isin(patch, group).mean() for group in groups]
                result.append(100 * (ring == 11).mean())
                yield key, [f"{v:.1f}" for v in result]


def main():
    candidates = list(catalog())
    selected, results = {}, {}
    for radar in dates:
        target = date.fromisoformat(radar)
        for key in sites:
            choices = [(abs((day - target).days), cloud, item["id"], item)
                       for site, day, cloud, item in candidates
                       if site == key and abs((day - target).days) <= 3]
            if choices:
                selected[radar, key] = min(choices)[-1]
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for item in {i["id"]: i for i in selected.values()}.values():
            keys = {key for (_, key), i in selected.items() if i is item}
            try:
                for key, row in measure(item, keys):
                    results[item["id"], key] = row
            except requests.HTTPError as error:
                if error.response.status_code in (403, 429):
                    raise
                print(item["id"], error, file=sys.stderr)
            except (ValueError, requests.RequestException, rasterio.errors.RasterioError) as error:
                print(item["id"], error, file=sys.stderr)
            print(item["id"], used, file=sys.stderr)
    out = csv.writer(sys.stdout)
    out.writerow(["radar", "scene"] + [f"{key}_{metric}" for key in sites
                 for metric in ("snow", "cloud", "shadow_dark", "bare_veg", "ring_snow")])
    for radar in dates:
        ids = [selected.get((radar, key), {}).get("id", "NA") for key in sites]
        row = [radar, "/".join(dict.fromkeys(ids))]
        for key, scene in zip(sites, ids):
            row.extend(results.get((scene, key), ["NA"] * 5))
        out.writerow(row)


if __name__ == "__main__":
    main()
