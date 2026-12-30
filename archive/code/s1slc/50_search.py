"""Catalogue search only (no images): Sentinel-1 bursts over every case, in the failure season of the failure year and of up to six earlier years.
Writes data/s1slc/coh/bursts.json and plan.json: per case and track the burst, the last pair before the failure, the partner pairs of earlier years and earlier weeks."""
import datetime as dt
import json
import sys
import time

import requests
from shapely.geometry import Point, shape

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

C = "./data/s1slc/coh"
API = "https://api.daac.asf.alaska.edu/services/search/param"
cases = json.load(open(f"{C}/cases.json"))
try:
    cat = json.load(open(f"{C}/bursts.json"))
except FileNotFoundError:
    cat = {}
T = lambda s: dt.datetime.fromisoformat(s)  # noqa: E731
MAX_LAST = 13.0      # days between the last pass and the earliest possible failure
WEEKS = 4            # the last pair and three before it, also in ordinary years
MAX_YEARS, MIN_YEARS, MAX_SHIFT = 4, 2, 12


def query(lon, lat, a, b):
    for k in range(4):
        try:
            with net_slot():
                r = requests.get(API, params={"dataset": "SLC-BURST", "intersectsWith": f"POINT({lon} {lat})", "output": "geojson", "start": a + "Z", "end": b + "Z", "maxResults": 2000}, timeout=90)
            if r.status_code == 200:
                return r.json()["features"]
        except requests.RequestException:
            pass
        time.sleep(5 * (k + 1))
    raise RuntimeError("search failed")


t0 = time.monotonic()
for k, c in cases.items():
    f = T(c["failure_utc"])
    cat.setdefault(k, {"years": [], "bursts": {}})
    for y in range(f.year, max(2014, f.year - 7), -1):
        if y in cat[k]["years"]:
            continue
        if time.monotonic() - t0 > 110:
            json.dump(cat, open(f"{C}/bursts.json", "w"))
            print("time budget used at", k, y)
            raise SystemExit
        g = f.replace(year=y)
        fs = query(*c["centre"], (g - dt.timedelta(days=75)).isoformat(), (g if y == f.year else g + dt.timedelta(days=20)).isoformat())
        for x in fs:
            p = x["properties"]
            if p["polarization"] not in ("VV", "HH"):
                continue
            key = f"{p['burst']['fullBurstID']}_{p['polarization']}"
            b = cat[k]["bursts"].setdefault(key, {"path": p["pathNumber"], "dir": p["flightDirection"][:4], "edge_km": [], "scenes": {}})
            b["edge_km"].append(round(shape(x["geometry"]).exterior.distance(Point(c["centre"])) * 111, 1))
            b["scenes"][p["startTime"][:19]] = p["sceneName"]
        cat[k]["years"].append(y)
    print(k, "years", cat[k]["years"], {b: (v["dir"], min(v["edge_km"]), len(v["scenes"])) for b, v in cat[k]["bursts"].items()}, flush=True)
json.dump(cat, open(f"{C}/bursts.json", "w"))

plan = {}
for k, c in cases.items():
    f = T(c["failure_utc"])
    out = {}
    for bid, b in cat[k]["bursts"].items():
        s = sorted((T(t), n) for t, n in b["scenes"].items())
        ev = [x for x in s if x[0].year == f.year or (f - x[0]).days < 80 and x[0] < f]
        ev = [x for x in ev if x[0] < f]
        if not ev:
            continue
        last = ev[-1]
        gap = (f - last[0]).total_seconds() / 86400

        def pair(end, step):
            q = [x for x in s if abs((end[0] - x[0]).total_seconds() / 86400 - step) < 1]
            return (q[0], end) if q else None

        r = {"track": b["path"], "dir": b["dir"], "edge_km": min(b["edge_km"]), "last_pass": last[0].isoformat(), "days_before": round(gap, 2)}
        step = 12 if pair(last, 12) else 24
        if gap > MAX_LAST or not pair(last, step):
            out[bid] = {**r, "why": "no pass in the last 13 days" if gap > MAX_LAST else "no 12 or 24 day pair"}
            continue
        r["step"] = step
        r["pairs"] = {}
        years = {}
        for w in range(WEEKS):
            e = min(ev, key=lambda x: abs((last[0] - x[0]).total_seconds() / 86400 - 12 * w))
            p = pair(e, step) if abs((last[0] - e[0]).total_seconds() / 86400 - 12 * w) < 1 else None
            if p:
                r["pairs"][f"{f.year}_w{w}"] = [p[0][1], p[1][1]]
            for y in range(f.year - 1, f.year - 7, -1):
                tgt = (last[0] - dt.timedelta(days=12 * w + step / 2)).replace(year=y)
                q = [pair(x, step) for x in s if x[0].year == y or abs((x[0] - tgt).days) < 40]
                q = [(abs(((a[0] + (z[0] - a[0]) / 2) - tgt).total_seconds()) / 86400, a, z) for a, z in (v for v in q if v)]
                q = [v for v in q if v[0] <= MAX_SHIFT]
                if q:
                    v = min(q, key=lambda v: v[0])
                    years.setdefault(y, {})[w] = [v[1][1], v[2][1], round(v[0], 1)]
        use = [y for y in sorted(years, reverse=True) if 0 in years[y]][:MAX_YEARS]
        for y in use:
            for w, v in years[y].items():
                r["pairs"][f"{y}_w{w}"] = v
        r["years"] = use
        if len(use) < MIN_YEARS:
            r["thin" if use else "why"] = f"only {len(use)} earlier years with images"
        out[bid] = r
    if any("why" not in r and "thin" not in r for r in out.values()):  # one-year tracks are run only where a case has nothing better
        for r in out.values():
            if "thin" in r:
                r["why"] = r.pop("thin")
    # one burst per track: the one that has a plan and holds the scar farthest from its edge; VV before HH
    best = {}
    for bid, r in sorted(out.items(), key=lambda t: ("why" in t[1], "thin" in t[1], t[0].endswith("HH"), -t[1]["edge_km"])):
        best.setdefault(r["track"], {**r, "burst": bid})
    plan[k] = sorted(best.values(), key=lambda r: r["days_before"])
    print(k, c["failure_utc"], [(r["track"], r["dir"], r["burst"].split("_")[-2:], r["days_before"], r.get("step"), r.get("years"), r.get("why", "ok"), len(r.get("pairs", {}))) for r in plan[k]])
json.dump(plan, open(f"{C}/plan.json", "w"), indent=1)
u = {tuple(v[:2]) for p in plan.values() for r in p if "why" not in r for v in r["pairs"].values()}
print("distinct pairs if everything were ordered:", len(u))
