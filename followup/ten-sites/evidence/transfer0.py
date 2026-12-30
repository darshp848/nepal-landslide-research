# Recorded outputs. The script writes fresh chains.csv and measurements.csv.
# All mm values are over the matched endpoints. Blank fields mean unavailable.
# nt, na = target and annulus pixel counts. Signed values are circular means.
# cell50/90 = percentiles of nonempty 1 km cells' median absolute closure.
# base/east = median absolute closure on identical support before/after
# sampling the direct phase and CC one pixel east.
# Synthetic null and positive perturbation, mm
SYNTHETIC_MM = (-1.0817426835241267e-15, 1.9999999999999993)

CHAINS_CSV = """frame,direct,status,short1,short2,short3,short4
088A_04321_131313,20180312_20180616,ok,20180312_20180405,20180405_20180429,20180429_20180523,20180523_20180616
088A_04321_131313,20190325_20190617,incompatible grids,20190325_20190412,20190412_20190506,20190506_20190524,20190524_20190617
139D_04415_131313,20200329_20200621,ok,20200329_20200416,20200416_20200510,20200510_20200603,20200603_20200621
139D_04415_131313,20220223_20220506,ok,20220223_20220319,20220319_20220412,20220412_20220506,
139D_04415_131313,20230630_20230922,ok,20230630_20230712,20230712_20230805,20230805_20230829,20230829_20230922
139D_04415_131313,20240425_20240718,ok,20240425_20240507,20240507_20240531,20240531_20240624,20240624_20240718
115D_04999_131313,20200619_20200923,ok,20200619_20200713,20200713_20200806,20200806_20200830,20200830_20200923
115D_04999_131313,20220621_20220901,HTTP 404 20220621_20220715.geo.diff_unfiltered_pha.tif,20220621_20220715,20220715_20220808,20220808_20220901,
115D_04999_131313,20250301_20250605,HTTP 404 20250301_20250325.geo.diff_unfiltered_pha.tif,20250301_20250325,20250325_20250418,20250418_20250512,20250512_20250605
115D_04999_131313,20250617_20250909,HTTP 404 20250617_20250629.geo.diff_unfiltered_pha.tif,20250617_20250629,20250629_20250723,20250723_20250816,20250816_20250909
115D_04999_131313,20210322_20210626,ok,20210322_20210415,20210415_20210509,20210509_20210602,20210602_20210626
115D_04999_131313,20220621_20220913,HTTP 404 20220621_20220703.geo.diff_unfiltered_pha.tif,20220621_20220703,20220703_20220727,20220727_20220820,20220820_20220913
"""

MEASUREMENTS_CSV = """frame,site,direct,cc,nt,target_mm,target_signed_mm,na,annulus_mm,annulus_signed_mm,ncells,cell50_mm,cell90_mm,nt_shift,t_base,t_east,na_shift,a_base,a_east
088A_04321_131313,Mille,20180312_20180616,0.2,0,insufficient,,0,,,13,2.1648,4.2391,0,,,0,,
088A_04321_131313,Mille,20180312_20180616,0.25,0,insufficient,,0,,,12,1.8166,3.6338,0,,,0,,
088A_04321_131313,Mille,20180312_20180616,0.4,0,insufficient,,0,,,5,3.5952,4.2232,0,,,0,,
088A_04321_131313,Randa,20180312_20180616,0.2,0,insufficient,,2,9.8228,13.7096,15,3.4539,9.3321,0,,,1,9.6574,0.3602
088A_04321_131313,Randa,20180312_20180616,0.25,0,insufficient,,0,,,12,3.4229,12.659,0,,,0,,
088A_04321_131313,Randa,20180312_20180616,0.4,0,insufficient,,0,,,2,7.8137,12.4604,0,,,0,,
139D_04415_131313,France,20200329_20200621,0.2,0,insufficient,,3,2.253,-4.1467,31,2.6673,8.4828,0,,,2,2.253,7.2199
139D_04415_131313,France,20200329_20200621,0.25,0,insufficient,,0,,,21,2.4089,7.3853,0,,,0,,
139D_04415_131313,France,20200329_20200621,0.4,0,insufficient,,0,,,14,1.5338,2.5117,0,,,0,,
139D_04415_131313,France,20220223_20220506,0.2,0,insufficient,,0,,,18,1.9293,6.5555,0,,,0,,
139D_04415_131313,France,20220223_20220506,0.25,0,insufficient,,0,,,16,2.2093,5.0608,0,,,0,,
139D_04415_131313,France,20220223_20220506,0.4,0,insufficient,,0,,,11,1.2766,4.3058,0,,,0,,
139D_04415_131313,France,20230630_20230922,0.2,0,insufficient,,184,1.1114,0.3719,58,1.7507,3.5982,0,,,170,1.0626,2.2447
139D_04415_131313,France,20230630_20230922,0.25,0,insufficient,,93,0.9536,0.2838,47,1.6395,3.987,0,,,83,0.9693,1.7665
139D_04415_131313,France,20230630_20230922,0.4,0,insufficient,,9,1.7113,-1.2917,20,1.2644,3.5008,0,,,8,1.1272,3.6402
139D_04415_131313,France,20240425_20240718,0.2,0,insufficient,,0,,,21,4.3738,6.4668,0,,,0,,
139D_04415_131313,France,20240425_20240718,0.25,0,insufficient,,0,,,19,4.3591,7.5373,0,,,0,,
139D_04415_131313,France,20240425_20240718,0.4,0,insufficient,,0,,,12,4.1379,4.9072,0,,,0,,
115D_04999_131313,California,20200619_20200923,0.2,0,insufficient,,14,2.3122,1.7982,34,1.7367,4.3863,0,,,7,2.2481,4.2236
115D_04999_131313,California,20200619_20200923,0.25,0,insufficient,,1,1.228,-1.228,20,1.3566,4.4111,0,,,1,1.228,4.2236
115D_04999_131313,California,20200619_20200923,0.4,0,insufficient,,0,,,7,1.0401,1.4487,0,,,0,,
115D_04999_131313,California,20210322_20210626,0.2,0,insufficient,,13,1.3135,-0.0063,24,2.4656,6.5717,0,,,8,1.6314,2.566
115D_04999_131313,California,20210322_20210626,0.25,0,insufficient,,2,1.1064,-0.579,15,1.6859,5.8675,0,,,0,,
115D_04999_131313,California,20210322_20210626,0.4,0,insufficient,,0,,,4,1.5487,2.5708,0,,,0,,
"""

# Replication source. Linux, Python 3.12.
# Cloud versions: requests 2.34.2, numpy 2.3.5, rasterio 1.5.2, pyproj 3.8.0.
# Run normally in a fresh directory. Use --cached to recompute from saved rows.
import csv
import math
import re
import signal
import struct
import sys
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import numpy as np
import rasterio
import requests
from affine import Affine
from pyproj import Geod
from rasterio.io import MemoryFile
from rasterio.windows import Window

J = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/"
C = "https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/"
sites = [
    ("088A_04321_131313", 2017, 2021,
     [("Mille", 7.204, 46.022), ("Randa", 7.772, 46.115)]),
    ("139D_04415_131313", 2020, 2025, [("France", 6.7, 45.25)]),
    ("115D_04999_131313", 2020, 2025, [("California", -123.72, 40.53)]),
]
kinds = ["diff_unfiltered_pha", "cc"]
s = requests.Session()
used = 0
limit = 600_000_000
geod = Geod(ellps="WGS84")
scale = 55.5 / (4 * np.pi)


def get(url, cap=8_000_000, span=None):
    global used
    headers = {"Accept-Encoding": "identity"}
    if span:
        headers["Range"] = "bytes=%d-%d" % span
    with s.get(url, headers=headers, stream=True, timeout=(8, 20)) as r:
        name = urlsplit(url).path.split("/")[-1]
        print(name, r.status_code, r.headers.get("Content-Length"),
              r.headers.get("Content-Range"), flush=True)
        if r.status_code in (403, 429):
            sys.exit("stop HTTP " + str(r.status_code))
        if r.status_code == 404:
            raise ValueError("HTTP 404 " + name)
        if r.status_code not in (200, 206):
            sys.exit("HTTP " + str(r.status_code))
        total = None
        if span and r.status_code == 206:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",
                                 r.headers["Content-Range"])
            start, end, total = map(int, match.groups())
            if (start, end) != span:
                sys.exit("range mismatch")
        n = int(r.headers.get("Content-Length", 0))
        cap = min(limit - used, cap)
        if n > cap or cap <= 0:
            sys.exit("size limit")
        b = r.raw.read(cap)
        used += len(b)
        if not n and len(b) == cap:
            sys.exit("cap")
        if n and len(b) != n:
            sys.exit("short read")
        if total and len(b) != end - start + 1:
            sys.exit("short range")
        return (b, total) if span else b


class Links(HTMLParser):
    def __init__(self, b):
        super().__init__()
        self.links = []
        self.feed(b.decode(errors="replace"))

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href", ""))


def base(f):
    return str(int(f[:3])) + "/" + f + "/"


def index(f):
    u = J + base(f) + "interferograms/"
    b = get(u)
    pairs = sorted(set(re.findall(r"\b\d{8}_\d{8}\b",
                                  b.decode(errors="replace"))))
    links = {urlsplit(x).path.rstrip("/").split("/")[-1]: x
             for x in Links(b).links}
    print(len(pairs), pairs[:2], pairs[-2:])
    return u, pairs, links


def day(x):
    return date.fromisoformat(x).toordinal()


def choose(pairs, lo, hi):
    graph = defaultdict(list)
    direct = []
    for p in pairs:
        a, b = p.split("_")
        if lo <= int(a[:4]) and int(b[:4]) <= hi:
            d = day(b) - day(a)
            if 0 < d <= 24:
                graph[a].append(b)
            if 72 <= d <= 96:
                direct.append((a, b))
    candidates = []
    for a, b in direct:
        # Breadth-first search on sorted dates gives the fewest short edges.
        q = [(a, [])]
        seen = {a}
        for x, path in q:
            if x == b:
                candidates.append((a, b, path + [a + "_" + b]))
                break
            for y in graph[x]:
                if y <= b and y not in seen:
                    seen.add(y)
                    q.append((y, path + [x + "_" + y]))
    selected = []
    for i in range(4):
        start = day(str(lo) + "0101")
        goal = start + (i + .5) * (day(str(hi + 1) + "0101") - start) / 4
        possible = [t for t in candidates
                    if all(t[1] < x or t[0] > y for x, y, _ in selected)]
        if possible:
            def rank(t):
                a, b, edges = t
                summer = a[:4] == b[:4] and "07" <= a[4:6] <= b[4:6] <= "09"
                return (not summer, abs((day(a) + day(b)) / 2 - goal),
                        len(edges), t)
            selected.append(min(possible, key=rank))
    return sorted(selected)


def files(u, href):
    return [urlsplit(x).path.rstrip("/").split("/")[-1]
            for x in Links(get(urljoin(u, href))).links]


def url(f, p, k):
    return C + base(f) + p + "/" + p + ".geo." + k + ".tif"


def header(f, p, k):
    path = url(f, p, k)
    b, total = get(path, 40_000_000, (0, 131071))
    if total is None:
        total = len(b)
    if b[:4] != b"II*\0":
        sys.exit("TIFF format")
    offset = struct.unpack_from("<I", b, 4)[0]
    tags = {}
    for i in range(struct.unpack_from("<H", b, offset)[0]):
        tag, typ, n, v = struct.unpack_from("<HHII", b, offset + 2 + i * 12)
        if tag in (273, 279, 278):
            fmt = {3: "H", 4: "I"}[typ]
            pos = v if n * struct.calcsize(fmt) > 4 else offset + 10 + i * 12
            tags[tag] = struct.unpack_from("<" + fmt * n, b, pos)
    return path, b, total, tags


def read(f, p, k, centers):
    path, b, total, tags = header(f, p, k)
    with MemoryFile(b) as m, m.open() as d:
        grid = (d.crs.to_epsg(), d.width, d.height, *tuple(d.transform)[:6])
        print("grid", grid, d.dtypes, d.nodata)
        if grid[0] != 4326 or d.transform.b or d.transform.d:
            raise ValueError("grid")
        xy = [(~d.transform) * (lon, lat) for _, lon, lat in centers]
        if any(not (0 < x < d.width and 0 < y < d.height) for x, y in xy):
            raise ValueError("outside")
        pad = math.ceil(5200 / 110000 / abs(d.transform.e)) + 2
        lo = max(0, int(min(y for x, y in xy)) - pad)
        hi = min(d.height, int(max(y for x, y in xy)) + pad + 1)
    step = tags[278][0]
    i, j = lo // step, (hi - 1) // step
    first = tags[273][i]
    last = tags[273][j] + tags[279][j] - 1
    if not (0 < first <= last < total and last - first < 40_000_000):
        sys.exit("strip bounds")
    if len(b) < total:
        part, size = get(path, 40_000_000, (first, last))
        if size is None:
            b = part
        else:
            if size != total:
                sys.exit("size changed")
            # Preserve TIFF offsets. GDAL reads only the requested strips.
            b = b[:first] + bytes(max(0, first - len(b))) + part
    with MemoryFile(b) as m, m.open() as d:
        arr = d.read(1, window=Window(0, lo, d.width, hi - lo), masked=True)
        if k == "cc" and d.dtypes[0] != "uint8":
            sys.exit("CC scale")
        a = arr.astype("float64").filled(np.nan)
        if k == "cc":
            a /= 255
        print("data", np.nanmin(a), np.nanmax(a), np.count_nonzero(a == 0))
        return grid, lo, a


def fetch(writer):
    for f, low, high, centers in sites:
        u, pairs, links = index(f)
        chains = choose(pairs, low, high)
        if f == sites[-1][0]:
            # Bounded California replacements for unavailable products.
            extra = choose(pairs, 2021, 2025)
            chains += [t for t in extra if t[0][:4] in ("2021", "2022")]
        print(f, chains)
        completed = []
        for a, b, edges in chains:
            if any(a <= y and b >= x for x, y in completed):
                continue
            if len(completed) == 4:
                break
            grid = None
            data = []
            try:
                for p in edges:
                    names = files(u, links[p])
                    if not all(p + ".geo." + k + ".tif" in names for k in kinds):
                        raise ValueError("missing href " + p)
                    for k in kinds:
                        g, lo, arr = read(f, p, k, centers)
                        if grid is not None and g != grid:
                            raise ValueError("incompatible grids")
                        grid = g
                        data.append(arr)
                completed.append((a, b))
                status = "ok"
                np.savez("cache/" + f + "_" + a + "_" + b,
                         grid=grid, lo=lo, edges=edges, data=data)
            except ValueError as e:
                status = str(e)
                print("skip", status)
            writer.writerow([f, edges[-1], status, *edges[:-1],
                             *[""] * (5 - len(edges))])
        print("bytes", used)


def wrap(x):
    return np.angle(np.exp(1j * x))


def test():
    days = np.array([0, 12, 36, 60, 84])
    phase = wrap(days * .4 / scale)
    short = wrap(np.diff(phase))
    direct = wrap(phase[-1] - phase[0])
    null = wrap(short.sum() - direct) * scale
    positive = wrap(short.sum() - (direct - 2 / scale)) * scale
    print("synthetic mm", null, positive)
    assert abs(null) < 1e-12 and abs(positive - 2) < 1e-12


def stats(z):
    if not z.size:
        return [0, "", ""]
    return [z.size, np.median(abs(z)) * scale,
            np.angle(np.exp(1j * z).mean()) * scale]


def measure():
    test()
    with open("measurements.csv", "w", newline="") as out:
        w = csv.writer(out)
        w.writerow(MEASUREMENTS_CSV.splitlines()[0].split(","))
        for f, _, _, centers in sites:
            for path in sorted(Path("cache").glob(f + "_*.npz")):
                with np.load(path) as saved:
                    grid, lo, edges, data = [
                        saved[k] for k in ("grid", "lo", "edges", "data")]
                phase, cc = data[::2], data[1::2]
                good = (np.isfinite(phase) & (abs(phase) <= np.pi + 1e-6)
                        & np.isfinite(cc) & (cc <= 1))
                quality = np.where(good, cc, -1)
                q = quality.min(0)
                east = np.roll(quality[-1], -1, axis=1)
                east[:, -1] = -1
                short = phase[:-1].sum(0)
                z = wrap(short - phase[-1])
                shifted = wrap(short - np.roll(phase[-1], -1, axis=1))
                row, col = np.indices(z.shape)
                lon, lat = Affine(*grid[3:]) * (col + .5, row + lo + .5)
                for name, x, y in centers:
                    az, _, r = geod.inv(np.full_like(lon, x),
                                        np.full_like(lat, y), lon, lat)
                    dx = r * np.sin(np.deg2rad(az))
                    dy = r * np.cos(np.deg2rad(az))
                    inside = ((dx >= -5000) & (dx < 5000)
                              & (dy >= -5000) & (dy < 5000))
                    cell = (np.floor((dx + 5000) / 1000)
                            + 10 * np.floor((dy + 5000) / 1000))
                    for threshold in [.2, .25, .4]:
                        valid = q >= threshold
                        target = valid & (r <= 200)
                        ann = valid & (r >= 600) & (r <= 2000)
                        cells = [
                            np.median(abs(z[valid & inside & (cell == i)])) * scale
                            for i in np.unique(cell[valid & inside])]
                        result = [f, name, edges[-1], threshold,
                                  *stats(z[target]), *stats(z[ann]), len(cells)]
                        if target.sum() < 4:
                            result[5:7] = ["insufficient", ""]
                        result.extend(np.percentile(cells, [50, 90])
                                      if cells else ["", ""])
                        for mask in [target, ann]:
                            both = mask & (east >= threshold)
                            result.extend([both.sum(), stats(z[both])[1],
                                           stats(shifted[both])[1]])
                        w.writerow([round(v, 4) if isinstance(v, float) else v
                                    for v in result])


if __name__ == "__main__":
    signal.alarm(710)
    if "--cached" not in sys.argv:
        Path("cache").mkdir()
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with open("chains.csv", "w", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(CHAINS_CSV.splitlines()[0].split(","))
                fetch(writer)
    measure()
