"""Finds records that may be one and the same collapse. Works on dates, places and sizes, never on names or on who listed it.

Two sets of limits in settings.json: "doubles" is strict and tested (PASSMARKS.md); "ask" is wide and only makes a list for a person."""
import json
import math
from pathlib import Path

from .model import parse_date, val
from .stations import km

SETTINGS = json.loads((Path(__file__).resolve().parents[1] / "settings.json").read_text())


def key(r):
    """The few numbers the finder uses."""
    b = parse_date(val(r, "date_latest"))
    a = parse_date(val(r, "date_earliest"))
    day = 86400.0
    t1 = b[1].timestamp() / day
    return dict(id=r["id"], lat=val(r, "lat"), lon=val(r, "lon"), err=val(r, "place_error_km") or 0.0,
                t0=a[0].timestamp() / day if a else None, t1=t1, timed=a is not None and a[0] == b[1], vol=val(r, "volume_m3"), area=val(r, "area_m2"), what=val(r, "what"))


def gap_days(p, q):
    """Whole days between the two date ranges; 0 when they touch. An unknown earliest date counts as long ago."""
    lo = lambda x: x["t0"] if x["t0"] is not None else -1e9
    return math.floor(max(0.0, lo(p) - q["t1"], lo(q) - p["t1"]))


def ratio(a, b):
    return max(a, b) / min(a, b) if a and b else 1.0


def clock_apart(p, q):
    """Minutes between two clock times, whatever the day; 0 unless both are known to the second."""
    if not (p["timed"] and q["timed"]):
        return 0.0
    d = abs(p["t1"] - q["t1"]) % 1.0
    return min(d, 1.0 - d) * 1440


def compare(p, q, s=None):
    """-> closeness (0 is closest) if the two may be one collapse, else None.

    Each of distance, days apart and size ratio has its own limit; a pair that comes near all limits at once is refused too.
    A wrong day keeps its clock time, so two times to the second must agree on the clock."""
    s = s or SETTINGS["doubles"]
    if p["what"] != q["what"] or abs(p["lat"] - q["lat"]) > 1.2:
        return None
    g = gap_days(p, q)
    if g > s["max_gap_days"] or clock_apart(p, q) > s["max_clock_minutes"]:
        return None
    d = km(p["lat"], p["lon"], q["lat"], q["lon"])
    room = s["max_km"] + min(s["error_weight"] * (p["err"] + q["err"]), 25.0)
    if d > room:
        return None
    rv, ra = ratio(p["vol"], q["vol"]), ratio(p["area"], q["area"])
    if rv > s["max_volume_ratio"] or ra > s["max_area_ratio"]:
        return None
    c = d / room + g / s["max_gap_days"] + max(math.log(rv) / math.log(s["max_volume_ratio"]), math.log(ra) / math.log(s["max_area_ratio"]))
    return round(c, 4) if c <= s["max_sum"] else None


def find(recs, s=None):
    """-> [(closeness, id, id)] for all pairs that may be the same, closest first"""
    ks = sorted((key(r) for r in recs), key=lambda k: k["lat"])
    out = []
    for i, p in enumerate(ks):
        for q in ks[i + 1:]:
            if q["lat"] - p["lat"] > 1.2:
                break
            c = compare(p, q, s)
            if c is not None:
                out.append((c, *sorted((p["id"], q["id"]))))
    return sorted(out)
