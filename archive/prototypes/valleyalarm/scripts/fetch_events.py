"""Download the known landslides and comparison earthquakes used in the tests, from open archives.

usage: python scripts/fetch_events.py FOLDER
Which event belongs to the development set and which to the held-out set was fixed here before any waveform was opened.
Read-only requests to the EarthScope and USGS archives; no account, no personal details.
"""
import json
import math
import pathlib
import random
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

BASE = "https://service.earthscope.org/fdsnws/"
USGS = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime={}&endtime={}&minmagnitude=3.8&maxmagnitude=6.6&maxdepth=40"
        "&minlatitude=57&maxlatitude=62.5&minlongitude=-154&maxlongitude=-133&eventtype=earthquake")
SLIDES = [  # name, start time as published, latitude, longitude, set
    ("steller2005", "2005-09-14T19:59:00", 60.22, -143.18, "dev"), ("steele2007", "2007-07-25T00:57:00", 61.10, -140.30, "dev"),
    ("meager2010", "2010-08-06T10:27:00", 50.62, -123.50, "dev"), ("lituya2012", "2012-06-11T22:23:54", 58.80, -137.40, "dev"),
    ("bingham2013a", "2013-04-11T03:30:46", 40.523, -112.151, "dev"), ("bingham2013b", "2013-04-11T05:05:46", 40.523, -112.151, "dev"),
    ("laperouse2014", "2014-02-16T14:24:29", 58.54, -137.07, "dev"), ("oso2014", "2014-03-22T17:37:22", 48.282, -121.848, "dev"),
    ("taan2015", "2015-10-18T05:18:26", 60.18, -141.19, "dev"), ("iliamna2016", "2016-05-22T07:57:50", 60.03, -153.09, "dev"),
    ("lamplugh2016", "2016-06-28T16:20:42", 58.78, -136.88, "held"), ("karrat2017", "2017-06-17T23:39:12", 71.64, -52.344, "held"),
    ("iliamna2019", "2019-06-21T00:03:12", 60.03, -153.09, "held"), ("elliot2020", "2020-11-28T14:12:00", 50.91, -124.63, "held"),
    ("yakutat2023", "2023-09-13T19:19:29", 60.151, -139.604, "held"), ("dickson2023", "2023-09-16T12:35:00", 72.797, -27.115, "held"),
    ("taiwan2025", "2025-07-21T09:53:59", 23.716, 121.295, "held"), ("tracyarm2025", "2025-08-10T13:26:43", 57.84, -133.09, "held"),
    ("yukon2026", "2026-10-11T08:00:12", 60.6, -140.3, "held")]


def get(url, data=None):
    for k in range(4):
        try:
            with urllib.request.urlopen(url, data=data, timeout=100) as r:
                return r.read() if r.status == 200 else b""
        except OSError as e:
            if getattr(e, "code", 0) in (204, 400, 404):
                return b""
            time.sleep(2 * 2 ** k)
    return None


def quakes(t0, t1, n, seed, which):
    """Equal random draws from magnitude 3.8-4.4, 4.4-5.0 and 5.0-6.6 in southern Alaska."""
    found, rng, pick = json.loads(get(USGS.format(t0, t1)))["features"], random.Random(seed), []
    for lo, hi in ((3.8, 4.4), (4.4, 5.0), (5.0, 6.7)):
        c = [f for f in found if lo <= f["properties"]["mag"] < hi]
        rng.shuffle(c)
        pick += c[:n // 3]
    when = lambda f: datetime.fromtimestamp(f["properties"]["time"] / 1e3, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")  # noqa: E731
    return [(f["id"], when(f), f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0], which, f["properties"]["mag"], f["geometry"]["coordinates"][2]) for f in pick]


def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 6371 * 2 * math.asin(math.sqrt(math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2))


def one(folder, event, kind):
    """One hour before to 15 minutes after, from up to 14 stations at least 8 km apart within 3.2 degrees."""
    name, when, lat, lon, which = event[:5]
    f = folder / f"{kind}_{name}.mseed"
    if f.with_suffix(".json").exists():
        return name, "have"
    t = datetime.fromisoformat(when)
    a, b = (t - timedelta(minutes=60)).isoformat(), (t + timedelta(minutes=15)).isoformat()
    s = get(BASE + f"station/1/query?latitude={lat}&longitude={lon}&maxradius=3.2&channel=BHZ,HHZ&starttime={a}&endtime={b}&level=channel&format=text&includerestricted=false")
    if not s:
        return name, "no stations"
    best = {}
    for line in s.decode().splitlines()[1:]:
        p = line.split("|")
        if not p[11] or p[13].upper() != "M/S":
            continue
        rank = (p[3] != "BHZ", p[2])
        if (p[0], p[1]) not in best or rank < best[p[0], p[1]][0]:
            best[p[0], p[1]] = (rank, dict(code=".".join(p[:4]), lat=float(p[4]), lon=float(p[5]), scale=float(p[11]), d=km(lat, lon, float(p[4]), float(p[5]))))
    sel = []
    for q in sorted((v[1] for v in best.values()), key=lambda q: q["d"]):
        if len(sel) < 14 and all(km(q["lat"], q["lon"], r["lat"], r["lon"]) > 8 for r in sel):
            sel.append(q)
    body = "\n".join(" ".join(x or "--" for x in q["code"].split(".")) + f" {a} {b}" for q in sel)
    w = get(BASE + "dataselect/1/query", data=body.encode())
    if not w:
        return name, "no data"
    f.write_bytes(w)
    f.with_suffix(".json").write_text(json.dumps(dict(id=name, kind=kind, time=when + "Z", lat=lat, lon=lon, set=which, mag=event[5] if len(event) > 5 else None,
                                                      depth=event[6] if len(event) > 6 else None, stations=sel)))
    return name, f"{len(sel)} stations, {len(w) // 1000} kB"


def main():
    folder = pathlib.Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(e, "slide") for e in SLIDES] + [(e, "quake") for e in quakes("2010-01-01", "2016-06-01", 45, 1, "dev") + quakes("2016-06-01", "2025-12-31", 60, 2, "held")]
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda j: one(folder, *j), jobs):
            print(*r, flush=True)


if __name__ == "__main__":
    main()
