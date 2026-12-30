#!/usr/bin/env python3
"""Writes plan.json: which recordings are replayed. Station lists and catalogues only, no waveforms.

    make_plan.py cases_scored.csv
"""
import csv
import json
import math
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import requests

DC = {"EARTHSCOPE": "https://service.earthscope.org", "ETH": "https://eida.ethz.ch"}
USGS = "https://earthquake.usgs.gov/fdsnws/event/1/query"
BROAD, SHORT = ("BHZ", "HHZ"), ("EHZ", "SHZ")


def km(a, b, c, d):
    p = math.pi / 180
    x = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))


def stations(dc, lat, lon, t):
    q = requests.get(DC[dc] + "/fdsnws/station/1/query", timeout=60, params=dict(
        latitude=lat, longitude=lon, maxradius=0.18, channel="BHZ,HHZ,EHZ,SHZ", level="channel", format="text",
        starttime=t[:19], endtime=(datetime.fromisoformat(t[:19]) + timedelta(hours=1)).isoformat()))
    out = {}
    for line in q.text.splitlines() if q.status_code == 200 else []:
        v = line.split("|")
        if line[0] == "#" or float(v[14] or 0) < 40:
            continue
        s = dict(dc=dc, net=v[0], sta=v[1], loc=v[2], cha=v[3], lat=float(v[4]), lon=float(v[5]), elev=float(v[6]),
                 rate=float(v[14]), sensor=v[10][:40], km=round(km(lat, lon, float(v[4]), float(v[5])), 1))
        if s["km"] <= 20:
            out.setdefault((s["sta"], s["cha"]), s)
    return sorted(out.values(), key=lambda s: (s["cha"] not in BROAD, s["km"], s["cha"], s["net"]))


def quakes(lat, lon, a, b, mag, n, r=100):
    q = requests.get(USGS, timeout=60, params=dict(format="csv", starttime=a, endtime=b, latitude=lat, longitude=lon,
                                                   maxradiuskm=r, minmagnitude=mag, orderby="magnitude", limit=n,
                                                   eventtype="earthquake"))
    return [dict(t=e["time"][:23], lat=float(e["latitude"]), lon=float(e["longitude"]), depth=float(e["depth"] or 0),
                 mag=float(e["mag"]), id=e["id"]) for e in csv.DictReader(q.text.splitlines())] if q.ok else []


def is_collapse(e, cases):
    """Some collapses are in the earthquake list themselves."""
    return any(abs((datetime.fromisoformat(e["t"]) - datetime.fromisoformat(c["t"])).total_seconds()) < 600 for c in cases)


def main():
    rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["lat"] and "T" in r["time_utc"]]

    def one(r):
        lat, lon = float(r["lat"]), float(r["lon"])
        s = stations("EARTHSCOPE", lat, lon, r["time_utc"]) + (stations("ETH", lat, lon, r["time_utc"]) if 5 < lon < 11 and 45 < lat < 48 else [])
        return dict(case=int(r["case"]), place=r["place"], t=r["time_utc"], lat=lat, lon=lon, volume_Mm3=r["volume_Mm3"],
                    type=r["type"], source=r["source"], stations=s)
    with ThreadPoolExecutor(8) as ex:
        cases = [c for c in ex.map(one, rows) if c["stations"]]

    # Earthquakes at the first station of each case, each station once.
    eq, seen = [], set()
    for c in cases:
        s = c["stations"][0]
        if s["sta"] in seen:
            continue
        seen.add(s["sta"])
        y = datetime.fromisoformat(c["t"])
        for e in quakes(s["lat"], s["lon"], (y - timedelta(days=365)).isoformat(), (y + timedelta(days=365)).isoformat(), 3, 6):
            if is_collapse(e, cases) or sum(x["stations"][0]["sta"] == s["sta"] for x in eq) == 3:
                continue
            eq.append(dict(e, stations=[s], km=round(km(e["lat"], e["lon"], s["lat"], s["lon"]), 1)))
    ut = dict(dc="EARTHSCOPE", net="21", sta="UT60", loc="00", cha="HHZ", lat=28.068554, lon=85.573135, elev=4208.6, rate=200.0, sensor="node")
    for e in quakes(ut["lat"], ut["lon"], "2022-11-10", "2026-05-15", 4, 6):
        eq.append(dict(e, stations=[ut], km=round(km(e["lat"], e["lon"], ut["lat"], ut["lon"]), 1)))

    # Background: station, first and last possible start day, number of stretches.
    rnd = random.Random(20261224)
    pool = [("EARTHSCOPE", "21", "UT60", "00", "HHZ", "2022-11-10", "2026-04-15", 3),
            ("EARTHSCOPE", "21", "UT57", "00", "HHZ", "2022-11-10", "2026-04-15", 2),
            ("EARTHSCOPE", "21", "UT59", "00", "HHZ", "2022-11-10", "2026-04-15", 1),
            ("EARTHSCOPE", "XF", "H0510", "", "BHZ", "2003-06-01", "2005-09-01", 1),   # near the border on the Bhote Koshi
            ("EARTHSCOPE", "XF", "H0655", "", "BHZ", "2003-06-01", "2005-09-01", 1),   # 5,113 m
            ("EARTHSCOPE", "XF", "NNAMC", "01", "BHZ", "2002-11-01", "2005-09-01", 1),
            ("ETH", "CH", "LAUCH", "", "BHZ", "2022-01-01", "2025-04-01", 1),
            ("ETH", "CH", "BERNI", "", "BHZ", "2022-01-01", "2025-04-01", 1),
            ("EARTHSCOPE", "AV", "ILSW", "", "BHZ", "2017-01-01", "2023-01-01", 1),
            ("EARTHSCOPE", "AK", "BCP", "", "BHZ", "2013-01-01", "2020-01-01", 1)]
    bg = []
    for dc, net, sta, loc, cha, a, b, n in pool:
        a, b = datetime.fromisoformat(a), datetime.fromisoformat(b)
        # Reserve start days follow the first ones: used in this order if a stretch has under 90 % of its data.
        days = [(a + timedelta(days=rnd.randrange((b - a).days))).date().isoformat() for _ in range(n + 6)]
        bg.append(dict(dc=dc, net=net, sta=sta, loc=loc, cha=cha, want=n, start_days=days))
    plan = dict(collapses=cases, earthquakes=eq, background=bg)
    (Path(__file__).parent / "plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n")
    print(len(cases), "collapses,", len(eq), "earthquakes,", sum(b["want"] for b in bg), "background stretches")


if __name__ == "__main__":
    main()
