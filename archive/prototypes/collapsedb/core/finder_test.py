"""The test of the doubles finder written down in PASSMARKS.md.

    python3 -m core.finder_test tune      look as often as you like
    python3 -m core.finder_test test      once, with the limits frozen
"""
import copy
import datetime as dt
import hashlib
import json
import math
import random
import sys

from . import build, doubles
from .model import known, parse_date, val
from .stations import km

S = doubles.SETTINGS


def half(r):
    square = f"{math.floor(val(r, 'lat') * 2)},{math.floor(val(r, 'lon') * 2)}"
    return "tune" if hashlib.sha256(square.encode()).digest()[0] < 128 else "test"


def move(d, days):
    a = parse_date(d)[0] + dt.timedelta(days)
    return a.strftime("%Y-%m-%d" if len(d) == 10 else "%Y-%m-%dT%H:%M:%S")


def plant(r, i, rng):
    p, c = S["planted"], copy.deepcopy(r)
    f = c["fields"]
    c["id"] = f"planted-{i}"
    days = rng.randint(-p["shift_days"], p["shift_days"])
    for n in ("date_earliest", "date_latest"):
        if val(r, n):
            f[n]["value"] = move(val(r, n), days)
    dist, way = rng.uniform(0, p["shift_km"]), rng.uniform(0, 2 * math.pi)
    f["lat"]["value"] = val(r, "lat") + dist * math.cos(way) / 111.2
    f["lon"]["value"] = val(r, "lon") + dist * math.sin(way) / (111.2 * math.cos(math.radians(val(r, "lat"))))
    grow = p["size_factor"] ** rng.uniform(-1, 1)
    for n in ("volume_m3", "area_m2"):
        if val(r, n):
            f[n]["value"] = val(r, n) * grow
    f["name"] = known("unnamed", "planted")
    return c, days, dist


def run(which, seed, limits=None):
    limits = limits or S["doubles"]
    recs = [r for r in build.singles([]) if val(r, "what") == "collapse" and half(r) == which]
    home = {r["id"]: r["fields"]["date_latest"]["source"] for r in recs}
    rng = random.Random(seed)
    copies = []
    for i, r in enumerate(rng.sample(sorted(recs, key=lambda r: r["id"]), S["planted"]["n"])):
        c, days, dist = plant(r, i, rng)
        c["from"] = r["id"]
        copies.append((c, days, dist))
    ks = {r["id"]: doubles.key(r) for r in recs}
    missed, others = [], 0
    for c, days, dist in copies:
        k = doubles.key(c)
        if doubles.compare(k, ks[c["from"]], limits) is None:
            missed.append((c["from"], days, round(dist, 1)))
        others += sum(doubles.compare(k, q, limits) is not None for i, q in ks.items() if i != c["from"])
    pairs = joined = hard = hard_joined = very = very_joined = 0
    wrong = []
    ids = sorted(ks)
    h = S["hard_pairs"]
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if home[a] != home[b]:
                continue
            p, q = ks[a], ks[b]
            pairs += 1
            if abs(p["lat"] - q["lat"]) > 1.2:
                continue
            hit = doubles.compare(p, q, limits) is not None
            joined += hit
            d = km(p["lat"], p["lon"], q["lat"], q["lon"])
            g = doubles.gap_days(p, q)
            if d <= h["max_km"] and g <= h["max_days"]:
                hard += 1
                hard_joined += hit
                if hit:
                    wrong.append((a, b, round(d, 1), g))
                if d <= limits["max_km"] and g <= limits["max_gap_days"]:
                    very += 1
                    very_joined += hit
    n = len(copies)
    return dict(half=which, records=len(recs), planted=n, found=n - len(missed), found_share=round(1 - len(missed) / n, 4), missed=missed,
                planted_also_near_another_record=others, all_pairs=pairs, all_joined=joined, hard_pairs=hard, hard_joined=hard_joined,
                hard_share=round(hard_joined / max(1, hard), 4), pairs_within_the_limits=very, of_these_joined=very_joined, wrong=wrong)


if __name__ == "__main__":
    which = sys.argv[1]
    out = run(which, S["seed"] if which == "test" else 1)
    print(json.dumps(out, indent=1))
