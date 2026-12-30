"""Builds the blind photo check: 100 flagged and 100 quiet patches, shuffled, without labels.

Usage: python build_kit.py patches.csv OUTDIR
Writes OUTDIR/places.kml (numbered circles), OUTDIR/answers.csv (empty answer sheet) and
OUTDIR/key_do_not_open/key.csv (which number is what). The seed is fixed, so the kit can be rebuilt.
"""
import csv
import math
import pathlib
import random
import re
import sys

SEED = 20261224
N = 100
SRC, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
YES = {"true", "1", "yes"}

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
flagged = {r["unit_id"]: r for r in rows if r["kind"] == "flagged" and r["survives_any_year_left_out"].strip().lower() in YES}
quiet = [r for r in rows if r["kind"] == "quiet" and r.get("too_close", "").strip().lower() not in YES]

rng = random.Random(SEED)
MAX_HEIGHT, MAX_SLOPE, MAX_FACING, MAX_AWAY = 300, 8, 60, 40000  # a pair must be alike, so that height, steepness or facing gives nothing away


def reach(r):
    """Distance from the centre that takes in nearly the whole patch, plus 70 m for the error in position."""
    lon, lat = float(r["centre_lon"]), float(r["centre_lat"])
    d = sorted(apart(lon, lat, float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", r["outline_wkt"]))
    return d[int(0.95 * (len(d) - 1))] + 70


def apart(lon1, lat1, lon2, lat2):
    return math.hypot((lon1 - lon2) * 111320 * math.cos(math.radians(lat1)), (lat1 - lat2) * 111320)


def unlike(f, q):
    """How different two patches are, or None if too different to be a pair."""
    turn = abs(float(f["facing_deg"]) - float(q["facing_deg"])) % 360
    parts = [abs(float(f["mean_height_m"]) - float(q["mean_height_m"])) / MAX_HEIGHT, abs(float(f["mean_slope_deg"]) - float(q["mean_slope_deg"])) / MAX_SLOPE,
             min(turn, 360 - turn) / MAX_FACING, apart(float(f["centre_lon"]), float(f["centre_lat"]), float(q["centre_lon"]), float(q["centre_lat"])) / MAX_AWAY]
    return sum(parts) if max(parts) <= 1 and f["ice_free"] == q["ice_free"] else None


can = sorted(flagged)
rng.shuffle(can)
places, used = [], set()
for u in can:
    if len(places) == 2 * N:
        break
    f = flagged[u]
    options = sorted((d, q["patch_id"], q) for q in quiet if q["patch_id"] not in used and (d := unlike(f, q)) is not None)
    for _, _, q in options:
        # one radius for both of a pair, so that the size of the circle gives nothing away
        radius = max(200, reach(f), reach(q))
        both = [(float(r["centre_lon"]), float(r["centre_lat"])) for r in (f, q)]
        free = all(apart(*c, p["lon"], p["lat"]) > radius + p["radius_m"] for c in both for p in places) and apart(*both[0], *both[1]) > 2 * radius
        if radius <= 700 and free:
            used.add(q["patch_id"])
            pair = len(places) // 2 + 1
            for r, c in zip((f, q), both):
                places.append({"pair": pair, "kind": r["kind"], "patch_id": r["patch_id"], "unit_id": r["unit_id"], "lon": c[0], "lat": c[1],
                               "radius_m": round(radius), "height_m": round(float(r["mean_height_m"]))})
            break
print("pairs:", len(places) // 2)
assert len(places) == 2 * N, len(places)
rng.shuffle(places)
for i, p in enumerate(places, 1):
    p["number"] = f"{i:03d}"


def ring(lon, lat, r):
    k = 111320.0
    pts = []
    for a in range(0, 361, 10):
        t = math.radians(a)
        pts.append(f"{lon + r * math.sin(t) / (k * math.cos(math.radians(lat))):.6f},{lat + r * math.cos(t) / k:.6f},0")
    return " ".join(pts)


OUT.mkdir(parents=True, exist_ok=True)
marks = "\n".join(
    f"""<Placemark><name>{p['number']}</name><styleUrl>#c</styleUrl><MultiGeometry><Point><coordinates>{p['lon']:.5f},{p['lat']:.5f},0</coordinates></Point>
<LinearRing><tessellate>1</tessellate><coordinates>{ring(p['lon'], p['lat'], p['radius_m'])}</coordinates></LinearRing></MultiGeometry></Placemark>"""
    for p in places)
(OUT / "places.kml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Photo check, 200 places</name>
<Style id="c"><LineStyle><color>ff00ffff</color><width>2.5</width></LineStyle><IconStyle><scale>0</scale></IconStyle><LabelStyle><scale>1.1</scale></LabelStyle></Style>
{marks}
</Document></kml>
""", encoding="utf-8", newline="\n")

with open(OUT / "answers.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Place", "Open in Google Earth", "Signs of a moving slope", "What is it", "Changed between two dates", "Notes"])
    for p in places:
        view = f"https://earth.google.com/web/@{p['lat']:.5f},{p['lon']:.5f},{p['height_m']}a,{max(1500, 5 * p['radius_m'])}d,35y,0h,0t,0r"
        w.writerow([int(p["number"]), f'=HYPERLINK("{view}","Open")', "", "", "", ""])

(OUT / "key_do_not_open").mkdir(exist_ok=True)
with open(OUT / "key_do_not_open" / "key.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, ["number", "pair", "kind", "patch_id", "unit_id", "lon", "lat", "radius_m", "height_m"])
    w.writeheader()
    w.writerows(places)
print("flagged that hold:", len(flagged), "with a quiet partner:", len(can), "places:", len(places))
