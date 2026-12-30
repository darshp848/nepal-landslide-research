import csv
import io
import sys

import numpy as np
import rasterio
import requests
import shapely
import tifffile
from rasterio.features import geometry_mask, geometry_window
from shapely.geometry import Point

import check

target = check.sites["P523"][0]
x, y = check.project.transform(85.06045, 28.70111)
extent = Point(x, y).buffer(1800, quad_segs=128)
check.sites = {"P523": (target, extent, None)}
check.params["datetime"] = "2025-11-24T00:00:00Z/2026-12-29T23:59:59Z"
check.used = 100_000_000  # Reserve half of check.py's 200 MB allowance.


def measure(item):
    href = item["assets"]["scl"]["href"]
    header, size = check.read_range(href, 0, 16383)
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
            win = geometry_window(ds, [extent], boundless=True)
            (top, bottom), (left, right) = win.toranges()
            assert 0 <= top < bottom <= ds.height and 0 <= left < right <= ds.width
        for row in range(top // 512, (bottom - 1) // 512 + 1):
            for col in range(left // 512, (right - 1) // 512 + 1):
                tile = row * 11 + col
                start = offsets[tile]
                data, total = check.read_range(href, start, start + counts[tile] - 1)
                assert total == size
                memory.seek(start)
                memory.write(data)
        with memory.open() as ds:
            values = ds.read(1, window=win)
            grid = ds.window_transform(win)
    np.savez_compressed(__file__+'.npz',scl=values,grid=tuple(grid))
    inside = geometry_mask([target], values.shape, grid, invert=True)
    rows, cols = np.indices(values.shape)
    east, north = grid * (cols + 0.5, rows + 0.5)
    radius = np.hypot(east - x, north - y)
    distance = shapely.distance(shapely.points(east, north), target)
    reference = (radius >= 600) & (radius <= 1800) & (distance > 240)
    comparison = (distance >= 160) & (distance <= 480)
    result = []
    for mask in (inside, reference, comparison):
        pixels = values[mask]
        snow = np.count_nonzero(pixels == 11)
        bare = np.count_nonzero(np.isin(pixels, [4, 5]))
        result.append((snow, bare, pixels.size))
    return result


def main():
    scenes = {}
    for _, day, cloud, item in check.catalog():
        if item["id"].split("_")[1] != "45RUM":
            continue
        candidate = (cloud, item["id"], item)
        if day not in scenes or candidate[:2] < scenes[day][:2]:
            scenes[day] = candidate
    print("Selected", len(scenes), file=sys.stderr)
    included, excluded, failures = [], [], []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for day, (_, name, item) in sorted(scenes.items()):
            date = day.strftime("%Y%m%d")
            try:
                regions = measure(item)
            except requests.HTTPError as error:
                if error.response.status_code in (403, 429):
                    raise
                failures.append((date, name, str(error)))
                continue
            except (KeyError, ValueError, requests.RequestException, rasterio.errors.RasterioError) as error:
                failures.append((date, name, str(error)))
                continue
            if all(5 * (s + b) >= 2 * n for s, b, n in regions[:2]):
                included.append([date] + [f"{100 * count / n:.1f}"
                                for s, b, n in regions for count in (s, b)])
            else:
                excluded.append([date] + [f"{100 * (s + b) / n:.1f}"
                                for s, b, n in regions[:2]])
            print(date, [n for _, _, n in regions], check.used - 100_000_000, file=sys.stderr)
    out = csv.writer(sys.stdout)
    out.writerow("date T_snow T_bare R_snow R_bare C_snow C_bare".split())
    out.writerows(included)
    print()
    out.writerow(["date", "T_known", "R_known"])
    out.writerows(excluded)
    print("Failures", failures, file=sys.stderr)


if __name__ == "__main__":
    main()

