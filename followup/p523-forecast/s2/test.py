from collections import Counter
import re
import itertools
from math import sin, cos, radians

import check as c
from check import np, shapely, x, y, poly, date, csv, requests, Path

scenes = {}
masks = {}
kept = []
fields = "id,date,orbit,tile_cloud_pct,point_bare_veg,point_snow,ring_bare_veg,status".split(",")


def orbit(item):
    p = item["properties"]
    if p.get("sat:relative_orbit") is not None:
        return int(p["sat:relative_orbit"])
    match = re.search(r"_R(\d{3})_", p["s2:product_uri"])
    if match:
        return int(match[1])
    return None


def screen(item):
    scl, grid = c.crop(item, "scl")
    row, col = np.indices(scl.shape)
    e, n = grid * (col + .5, row + .5)
    point = np.hypot(e - x, n - y) <= 40
    distance = shapely.distance(shapely.points(e, n), poly)
    ring = (distance >= 160) & (distance <= 480)
    good = np.isin(scl, [4, 5])
    masks[item["id"]] = good, grid
    return good[point].mean(), (scl[point] == 11).mean(), good[ring].mean()


def failure(exc):
    if isinstance(exc, requests.HTTPError) and exc.response.status_code in (401, 403, 407, 429, 451):
        raise SystemExit(f"Stop on HTTP {exc.response.status_code}")
    if "Transfer limit" in str(exc):
        raise SystemExit(str(exc))
    return f"{type(exc).__name__} {exc}"


axis = np.array([sin(radians(26.06)), cos(radians(26.06))])
ring = c.outer.difference(c.inner)
controls = [(x+i, y+j) for i in range(-800, 801, 100) for j in range(-900, 901, 100)
            if ring.covers(shapely.box(x+i-50, y+j-50, x+i+50, y+j+50))]
images = {}


def image(key, band):
    if key not in images:
        red, grid = c.crop(scenes[key], band)
        good, scl_grid = masks[key]
        r, col = np.indices(red.shape)
        sc, sr = (~scl_grid) * (grid * (col+.5, r+.5))
        valid = good[sr.astype(int), sc.astype(int)] & (red != 0)
        images[key] = red.astype(float), valid, grid
    return images[key]


def window(img, center, radius):
    red, valid, grid = img
    col, row = (~grid) * center
    assert np.allclose([col, row], np.round([col, row]))
    col, row = round(col), round(row)
    sl = np.s_[row-radius:row+radius, col-radius:col+radius]
    return red[sl], valid[sl]


def match(first, second, center):
    a, ma = window(first, center, 5)
    b, mb = window(second, center, 8)
    if ma.sum() < 75 or mb[3:13, 3:13].sum() < 75:
        return None, None, "fixed_valid"
    scores = np.full((7,7), np.nan)
    for row, col in np.ndindex(scores.shape):
        sl = np.s_[row:row+10, col:col+10]
        valid = ma & mb[sl]
        if valid.sum() < 75:
            continue
        left, right = a[valid], b[sl][valid]
        left -= left.mean()
        right -= right.mean()
        norm = np.linalg.norm(left) * np.linalg.norm(right)
        if norm:
            scores[row,col] = left @ right / norm
    if np.isnan(scores).all():
        return None, None, "overlap_or_flat"
    r, j = np.unravel_index(np.nanargmax(scores), scores.shape)
    peak = scores[r,j]
    if peak < .7:
        return None, peak, "low_ncc"
    if r in (0,6) or j in (0,6):
        return None, peak, "edge"
    patch = scores[r-1:r+2, j-1:j+2]
    if not np.isfinite(patch).all():
        return None, peak, "missing_neighbors"
    # Central differences of the local quadratic, with rows increasing south.
    gradient = np.array([patch[1,2]-patch[1,0], patch[2,1]-patch[0,1]]) / 2
    cross = (patch[2,2]-patch[2,0]-patch[0,2]+patch[0,0])/4
    hessian = np.array([[patch[1,2]+patch[1,0]-2*peak, cross],
                        [cross, patch[2,1]+patch[0,1]-2*peak]])
    if np.linalg.eigvalsh(hessian)[-1] >= 0:
        return None, peak, "curvature"
    offset = np.linalg.solve(-hessian, gradient)
    if np.max(abs(offset)) > 1:
        return None, peak, "refinement"
    return (np.array([j-3,r-3])+offset)*[10,-10], peak, "ok"


def pairs():
    options = []
    for a,b in itertools.combinations(kept, 2):
        first, last = a["date"], b["date"]
        gap = abs(first.timetuple().tm_yday-last.timetuple().tm_yday)
        if a["orbit"] is None or a["orbit"] != b["orbit"]:
            continue
        if last < first.replace(year=first.year+3) or gap > 30:
            continue
        options.append(dict(earlier=a["id"], later=b["id"], orbit=a["orbit"],
                            days=(last-first).days, doy_gap=gap))
    return sorted(options, key=lambda p: (-p["days"], p["doy_gap"]))[:15]


def evaluate(pair):
    a, b = (image(pair[k], pair["band"]) for k in ("earlier", "later"))
    if pair["direction"] == "reverse":
        a, b = b, a
    target, peak, status = match(a, b, (x,y))
    results = [match(a,b,center) for center in controls]
    counts = Counter(z[2] for z in results)
    vectors = np.array([z[0] for z in results if z[2] == "ok"])
    pair.update(ncc=peak, controls=len(vectors), failed_controls=len(controls)-len(vectors),
                control_failures=" ".join(f"{k}={v}" for k,v in sorted(counts.items()) if k != "ok"))
    if target is not None:
        pair.update(raw_E_m=target[0], raw_N_m=target[1])
    if len(vectors) < 8:
        pair["status"] = "few_controls" if status == "ok" else status+"+few_controls"
        return
    median = np.median(vectors, axis=0)
    p90 = np.percentile(abs((vectors-median) @ axis), 90)
    pair.update(median_E_m=median[0], median_N_m=median[1], control_abs_p90_m=p90)
    pair["status"] = status
    if target is not None:
        corrected = target - median
        pair.update(E_m=corrected[0], N_m=corrected[1], along_m=corrected @ axis)


def run_pairs():
    columns = ("band direction earlier later orbit days doy_gap status ncc controls "
               "failed_controls raw_E_m raw_N_m median_E_m median_N_m E_m N_m "
               "along_m control_abs_p90_m roundtrip_m control_failures").split()
    options = pairs()
    for band in ("red", "nir"):
        images.clear()
        with open(band + ".csv", "w") as out:
            writer = csv.DictWriter(out, columns)
            writer.writeheader()
            for pair in options:
                forward = dict(pair, band=band, direction="forward")
                reverse = dict(pair, band=band, direction="reverse")
                for row in (forward, reverse):
                    try:
                        evaluate(row)
                    except Exception as exc:
                        row["status"] = failure(exc)
                if forward["status"] == reverse["status"] == "ok":
                    e = forward["E_m"] + reverse["E_m"]
                    n = forward["N_m"] + reverse["N_m"]
                    reverse["roundtrip_m"] = np.hypot(e, n)
                for row in (forward, reverse):
                    writer.writerow({k: round(v, 4) if isinstance(v, float) else v
                                     for k, v in row.items()})
                out.flush()


def resume():
    if Path("bytes.txt").exists():
        c.used = int(Path("bytes.txt").read_text())
    with open("scenes.csv") as source:
        for row in csv.DictReader(source):
            if row["status"] != "kept":
                continue
            key = row["id"]
            day = row["date"]
            c.params["datetime"] = f"{day}T00:00:00Z/{day}T23:59:59Z"
            item = next(t[-1] for t in c.catalog() if t[-1]["id"] == key)
            scenes[key] = item
            row["date"] = date.fromisoformat(day)
            row["orbit"] = int(row["orbit"])
            assert orbit(item) == row["orbit"]
            assert np.allclose(screen(item), [float(row[k]) for k in fields[4:7]])
            kept.append(row)


if __name__ == "__main__":
    try:
        resume()
        run_pairs()
    finally:
        Path("bytes.txt").write_text(str(c.used))
