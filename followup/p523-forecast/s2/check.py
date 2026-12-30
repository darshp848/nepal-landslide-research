import csv
import io
import tifffile
import json
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
import requests
import shapely
from pyproj import Transformer
from rasterio.features import geometry_window
from shapely import wkt
from shapely.geometry import Point, shape
from shapely.ops import transform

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


x, y = 310600, 3176360
poly, outer, inner = sites["P523"]
extent = outer.buffer(100).union(Point(x, y).buffer(100))
cache = Path("ranges")
cache.mkdir(exist_ok=True)


def block(item, band, start, end):
    path = cache / f"{item['id']}.{band}.{start}.{end}"
    if path.exists():
        return path.read_bytes()
    data, total = read_range(item["assets"][band]["href"], start, end)
    path.write_bytes(data)
    return data


def crop(item, band):
    header = block(item, band, 0, 16383)
    with tifffile.TiffFile(io.BytesIO(header)) as tif:
        page = tif.pages[0]
        assert page.is_tiled and page.tilewidth == page.tilelength
        side = page.tilewidth
        offsets, counts = page.dataoffsets, page.databytecounts
    assert min(offsets) >= len(header)
    with rasterio.io.MemoryFile() as memory:
        memory.write(header)
        memory.seek(max(a + b for a, b in zip(offsets, counts)))
        memory.write(b"\0")
        with memory.open() as ds:
            res = 20 if band == "scl" else 10
            assert ds.crs.to_epsg() == 32645 and ds.res == (res, res)
            assert ds.transform.a == res and ds.transform.e == -res
            win = geometry_window(ds, [extent], boundless=True)
            (top, bottom), (left, right) = win.toranges()
            assert 0 <= top < bottom <= ds.height and 0 <= left < right <= ds.width
            stride = (ds.width + side - 1) // side
        for row in range(top // side, (bottom - 1) // side + 1):
            for col in range(left // side, (right - 1) // side + 1):
                tile = row * stride + col
                start = offsets[tile]
                data = block(item, band, start, start + counts[tile] - 1)
                memory.seek(start)
                memory.write(data)
        with memory.open() as ds:
            return ds.read(1, window=win), ds.window_transform(win)
