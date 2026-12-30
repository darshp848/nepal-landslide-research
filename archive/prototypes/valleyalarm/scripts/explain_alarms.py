"""For each level 1 on real data: is it a listed collapse, and if not, which catalogued earthquake fits in time?

usage: python scripts/explain_alarms.py LEVEL1.csv CATALOGUE.csv... (USGS csv files)   writes LEVEL1_explained.csv
An earthquake "fits" if its waves (8 to 2.8 km/s, plus 400 s) pass the network at the alarm. With many earthquakes a day a
fit is a likely cause, not a proof. The list of known collapses and the matching rule are those of PREREGISTRATION.md.
"""
import csv
import sys
from datetime import datetime

from valleyalarm.geo import dist_km
from valleyalarm.simulate.campaign import read_csv, write_csv

KNOWN = [("26 Aug 2026 collapse", "2026-08-26T02:52:10+00:00", "2026-08-26T02:52:10+00:00", 28.288, 85.527),
         ("26 Aug 2026 second slide", "2026-08-26T06:00:35+00:00", "2026-08-26T06:00:35+00:00", 28.288, 85.527),
         ("10 Oct 2026 collapse", "2026-10-10T22:37:40+00:00", "2026-10-10T22:38:58+00:00", 28.53, 84.94)]


def stamp(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def known(t, lat, lon, r90):
    for name, a, b, la, lo in KNOWN:
        if stamp(a) - 120 <= t <= stamp(b) + 120 and dist_km(lat, lon, la, lo) <= r90 + 50:
            return name
    return ""


def cause(t, quakes, lat=28.2, lon=85.5):
    best = None
    for q in quakes:
        d = float(dist_km(lat, lon, q[1], q[2]))
        if d / 13 - 60 <= t - q[0] <= d / 2.8 + 400:
            size = q[3] - 0.0008 * d            # larger and nearer first
            if best is None or size > best[0]:
                best = (size, f"M{q[3]:.1f}, {d:.0f} km away, {t - q[0]:.0f} s earlier")
    return best[1] if best else "nothing in the catalogue"


def main():
    quakes = {}
    for f in sys.argv[2:]:
        with open(f, encoding="utf-8") as h:
            for r in csv.DictReader(h):
                quakes[r["id"]] = (stamp(r["time"]), float(r["latitude"]), float(r["longitude"]), float(r["mag"]))
    rows = [r for r in read_csv(sys.argv[1]) if r["time"] != "none"]
    for r in rows:
        t = stamp(r["start"])
        r["true_collapse"] = known(t, float(r["lat"]), float(r["lon"]), float(r["r90_km"]))
        r["likely_cause"] = "" if r["true_collapse"] else cause(t, quakes.values())
        print(r["start"], r["true_collapse"] or "FALSE: " + r["likely_cause"], "| index", r["index"], "force", r["log_force"], "r90", r["r90_km"])
    if rows:
        write_csv(sys.argv[1].replace("_level1.csv", "_level1_explained.csv"), rows, open(sys.argv[1], encoding="utf-8").readline()[2:].strip() + " Causes from the USGS catalogue, looked up after the run.")


if __name__ == "__main__":
    main()
