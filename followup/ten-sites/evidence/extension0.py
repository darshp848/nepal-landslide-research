# Recorded offsets.csv. Each position uses the same n pixels.
# min_mm, median_mm and max_mm summarize N, S, E and W only.
OFFSETS_CSV = """site,direct,n,status,zero_mm,N_mm,S_mm,E_mm,W_mm,min_mm,median_mm,max_mm
Mille,20180312_20180616,40,ok,1.079,2.9349,1.9789,2.1682,1.8311,1.8311,2.0736,2.9349
Randa,20180312_20180616,6,lt10,1.6803,7.9349,5.8134,7.4073,1.8875,,,
France,20200329_20200621,137,ok,1.3782,3.1494,2.9495,2.4745,2.5742,2.4745,2.7619,3.1494
France,20220223_20220506,63,ok,0.7887,3.4336,3.3921,2.8887,2.8865,2.8865,3.1404,3.4336
France,20230630_20230922,409,ok,1.2729,2.4756,2.5218,2.3698,2.0956,2.0956,2.4227,2.5218
France,20240425_20240718,127,ok,3.6099,4.7931,4.6767,3.3655,4.2043,3.3655,4.4405,4.7931
California,20200619_20200923,107,ok,0.9825,1.7185,2.1617,1.7995,1.7632,1.7185,1.7814,2.1617
California,20210322_20210626,52,ok,1.0518,1.6753,2.8559,2.3633,2.7087,1.6753,2.536,2.8559
"""

# Use the cache subdirectory populated by transfer0.py alongside this script.
import csv
from pathlib import Path

import numpy as np
from affine import Affine
from pyproj import Geod

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
GEOD = Geod(ellps="WGS84")
SCALE = 55.5 / (4 * np.pi)
SITES = {
    "088A_04321_131313": [("Mille", 7.204, 46.022), ("Randa", 7.772, 46.115)],
    "139D_04415_131313": [("France", 6.7, 45.25)],
    "115D_04999_131313": [("California", -123.72, 40.53)],
}
REGIONS = {"139D_04415_131313": "ALPF", "115D_04999_131313": "CALI"}
OFFSETS = [(0, 0), (-1, 0), (1, 0), (0, 1), (0, -1)]


def load_chain(frame, direct):
    with np.load(CACHE / f"{frame}_{direct}.npz") as archive:
        grid, lo, data = (archive[k] for k in ("grid", "lo", "data"))
        assert archive["edges"][-1] == direct
    phase, cc = data[::2], data[1::2]
    valid = (np.isfinite(phase) & (abs(phase) <= np.pi + 1e-6)
             & np.isfinite(cc) & (cc >= .25) & (cc <= 1))
    transform = Affine(*grid[3:]) * Affine.translation(0, int(lo))
    assert grid[0] == 4326 and transform.a > 0 and transform.e < 0
    assert transform.b == transform.d == 0
    return transform, phase[:-1].sum(0), phase[-1], valid.all(0), valid[-1]


def closure(short, direct):
    return abs(np.angle(np.exp(1j * (short - direct)))) * SCALE


def square(chain, x, y):
    transform, short, direct, valid, last = chain
    rows, cols = np.nonzero(valid)
    lon, lat = transform * (cols + .5, rows + .5)
    az, _, distance = GEOD.inv(np.full_like(lon, x), np.full_like(lat, y), lon, lat)
    dx = distance * np.sin(np.deg2rad(az))
    dy = distance * np.cos(np.deg2rad(az))
    keep = ((dx >= -5000) & (dx < 5000) & (dy >= -5000) & (dy < 5000)
            & (rows > 0) & (rows < last.shape[0] - 1)
            & (cols > 0) & (cols < last.shape[1] - 1))
    rows, cols = rows[keep], cols[keep]
    common = np.ones(len(rows), dtype=bool)
    for dr, dc in OFFSETS:
        common &= last[rows + dr, cols + dc]
    rows, cols = rows[common], cols[common]
    n = len(rows)
    medians = [np.median(closure(short[rows, cols], direct[rows + dr, cols + dc]))
               for dr, dc in OFFSETS] if n else [""] * 5
    summary = [min(medians[1:]), np.median(medians[1:]), max(medians[1:])] if n >= 10 else [""] * 3
    return [n, "lt10" if n < 10 else "ok", *medians, *summary]


def write(name, header, rows):
    with (ROOT / name).open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(header.split(","))
        for row in rows:
            writer.writerow([round(v, 4) if isinstance(v, float) else v for v in row])


def inventory(chain, centers):
    transform, short, direct, valid, _ = chain
    height, width = valid.shape
    left, top = transform * (0, 0)
    right, bottom = transform * (width, height)
    rows, cols = np.nonzero(valid)
    lon, lat = transform * (cols + .5, rows + .5)
    full = 0
    measured = []
    for label, x, y in centers:
        # Disc containment uses the cached outer pixel edges. Find the
        # longitude extrema of a geodesic circle by refining its bearings.
        north = GEOD.fwd(x, y, 0, 300)[1]
        south = GEOD.fwd(x, y, 180, 300)[1]
        low, high = 0., 180.
        for _ in range(45):
            a = (2 * low + high) / 3
            b = (low + 2 * high) / 3
            if GEOD.fwd(x, y, a, 300)[0] < GEOD.fwd(x, y, b, 300)[0]:
                low = a
            else:
                high = b
        east = GEOD.fwd(x, y, (low + high) / 2, 300)[0]
        west = 2 * x - east
        full += int(left <= west and east <= right and bottom <= south and north <= top)
        _, _, distance = GEOD.inv(np.full_like(lon, x), np.full_like(lat, y), lon, lat)
        hits = distance <= 300
        n = int(hits.sum())
        if n >= 4:
            r, c = rows[hits], cols[hits]
            measured.append([label, n, np.median(closure(short[r,c], direct[r,c]))])
    return full, measured


def read_centers(path):
    centers = {"ALPF": [], "CALI": []}
    with path.open() as source:
        for i, row in enumerate(csv.DictReader(source), 1):
            centers[row["region"]].append(
                (row.get("id") or str(i), float(row["lon"]), float(row["lat"])))
    if sum(map(len, centers.values())) != 19:
        raise ValueError("Expected 19 inventory centroids")
    return centers


def main():
    results = []
    source_path = ROOT / "centroids.csv"
    centers = read_centers(source_path) if source_path.exists() else None
    coverage, locations = [], []
    with (ROOT / "transfer_chains_csv.csv").open() as source:
        records = list(csv.DictReader(source))
    for record in records:
        if record["status"] != "ok":
            continue
        frame, direct = record["frame"], record["direct"]
        chain = load_chain(frame, direct)
        if centers is not None and frame in REGIONS:
            region = REGIONS[frame]
            full, measured = inventory(chain, centers[region])
            coverage.append([region, direct, len(centers[region]), full, len(measured)])
            locations.extend([region, direct, *row] for row in measured)
        for name, x, y in SITES[frame]:
            results.append([name, direct, *square(chain, x, y)])
    if centers is not None:
        write("coverage.csv", "region,direct,nominal,full_disc,ge4", coverage)
        write("locations.csv", "region,direct,id,n,median_mm", locations)
    write("offsets.csv", "site,direct,n,status,zero_mm,N_mm,S_mm,E_mm,W_mm,min_mm,median_mm,max_mm", results)


if __name__ == "__main__":
    main()
