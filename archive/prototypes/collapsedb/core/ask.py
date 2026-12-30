"""The three questions, and a plain summary. Every answer says what it leaves out."""
from collections import Counter

from . import build
from .model import parse_date, val

COMPLETE = {  # lists made by going through every image of an area, so that "no entry" means something
    "saint-elias": ("Saint Elias, Alaska", 1984, 2019), "chugach": ("Chugach, Alaska", 1984, 2024), "glacier-bay": ("Glacier Bay, Alaska", 1984, 2016)}


def collapses(recs):
    return [r for r in recs if val(r, "what") == "collapse"]


def year(r):
    """The year, if both possible dates lie in the same one."""
    a, b = val(r, "date_earliest"), val(r, "date_latest")
    return int(b[:4]) if a and a[:4] == b[:4] else None


def lists_of(r):
    return {g.get("source") for n in ("lat", "date_latest") for g in [r["fields"][n]] + r["fields"][n].get("others", [])}


def again(recs, say=print):
    """How many collapses per year come down at places that failed before?"""
    c = collapses(recs)
    unknown = [r for r in c if r["fields"]["earlier_here"]["status"] == "not_known"]
    rep = [r for r in c if val(r, "earlier_here")]
    spots = {val(r, "place_group") for r in rep}
    say(f"{len(rep)} of {len(c)} collapses came down where this list already held a surely earlier one (same spot within the position errors), at {len(spots)} places.")
    wide = sum(bool(build.before(r, g)) for g in build.places(recs, 1.0) for r in g)
    say(f"If everything within 1 km counted as one place it would be {wide}. The answer depends on that choice.")
    say("\nWhole-area image surveys, where a missing entry means something (0.1 km2 and larger):")
    out = {}
    for key, (name, y0, y1) in COMPLETE.items():
        mine = [r for r in c if key in lists_of(r)]
        r2 = [r for r in mine if val(r, "earlier_here")]
        n = y1 - y0 + 1
        out[key] = (len(r2), len(mine), n)
        say(f"  {name}, {y0} to {y1}: {len(r2)} of {len(mine)} at a place that failed before = {len(r2) / n:.1f} a year in the whole area")
    say("\nPer year, all lists (years with at least one; a collapse whose date spans two years is not shown):")
    years = Counter(year(r) for r in rep)
    row = [f"{y}: {n}" for y, n in sorted((y, n) for y, n in years.items() if y)]
    for i in range(0, len(row), 10):
        say("  " + "   ".join(row[i:i + 10]))
    recent = sum(n for y, n in years.items() if y and 2000 <= y <= 2024)
    say(f"  2000 to 2024 together: {recent}, or {recent / 25:.1f} a year. Date spans two years: {years[None]}.")
    say(f"\nLeft out: {len(unknown)} collapses whose place is too vague. The per-year numbers grow with watching, not only")
    say("with collapses: only the three surveys can be read as a rate. The first collapse listed at a place never counts, and the place may")
    say("have failed before anybody looked. For glacier-failure entries the place is the glacier, not the exact spot.")
    return dict(repeats=len(rep), collapses=len(c), places=len(spots), surveys=out, per_year={str(k): v for k, v in years.items()})


def station(recs, say=print, radius_field="stations_20km"):
    """Which collapses had an open seismic station within 20 km?"""
    c = collapses(recs)
    yes = [r for r in c if val(r, radius_field)]
    no = [r for r in c if r["fields"][radius_field]["status"] == "looked_none"]
    unk = [r for r in c if r["fields"][radius_field]["status"] == "not_known"]
    vague = [r for r in yes if (parse_date(val(r, "date_latest"))[1] - parse_date(val(r, "date_earliest"))[0]).days > 366 or (val(r, "place_error_km") or 0) > 10]
    say(f"{len(yes)} of {len(c)} collapses had at least one open station within 20 km; {len(no)} had none; {len(unk)} cannot be said (no earliest date).")
    say(f"In {len(vague)} of the {len(yes)} the date spans more than a year or the place is off by more than 10 km, so the answer is weak.\n")
    say("date         nearest station      heard to km  volume m3   place")
    for r in yes:
        v = val(r, "volume_m3")
        say(f"{val(r, 'date_latest')[:10]}   {(val(r, 'nearest_stations') or '').split(';')[0]:<20} {val(r, 'heard_to_km') or '?':>10}  {format(v, '.3g') if v else '?':>9}   {val(r, 'name')[:60]}  [{r['id']}]")
    say("\n'Listed as open' does not prove that the station recorded that minute. Networks that are not open, and many old ones, are missing\nfrom the station lists: 'none' means none in the open lists.")
    return dict(yes=[r["id"] for r in yes], none=len(no), not_known=len(unk), weak=len(vague))


def images(recs, say=print):
    """Which collapses were found only in images?"""
    c = collapses(recs)
    only = [r for r in c if (s := val(r, "seen_by")) and set(s) <= {"satellite_image", "photo"}]
    unk = [r for r in c if val(r, "seen_by") is None]
    say(f"{len(only)} of {len(c)} collapses are known only from images. For {len(unk)} the lists do not say how they were found.")
    near = [r for r in only if val(r, "stations_20km")]
    say(f"{len(near)} of the {len(only)} had an open station within 20 km, {sum(1 for r in only if val(r, 'stations_100km'))} within 100 km. "
        "We know of no search of those recordings; they could serve as a test set.\n")
    for k, n in Counter(r["id"].split("-")[0] for r in only).most_common():
        say(f"  {n:>4}  from the list {k}")
    say("\ndate range                 area km2  stations within 20 / 100 km   id")
    for r in only:
        a = val(r, "area_m2")
        say(f"{val(r, 'date_earliest') or '?':<10} to {val(r, 'date_latest')[:10]}   {a / 1e6 if a else 0:>7.2f}   {val(r, 'stations_20km') or 0:>4} / {val(r, 'stations_100km') or 0:<4}                 {r['id']}")
    say("\nAll of these come from Alaska, because only there somebody went through every image and published the list.")
    return dict(only=[r["id"] for r in only], not_known=len(unk), near=len(near))


def summary(recs, say=print):
    c = collapses(recs)
    say(f"{len(recs)} records: {len(c)} collapses and {len(recs) - len(c)} false warnings.")
    st = Counter(r["fields"]["harm"]["status"] if val(r, "harm") is None else val(r, "harm") for r in c)
    say("Harm: " + ", ".join(f"{n} {dict(looked_none='harmless', not_known='not known').get(k, k)}" for k, n in st.most_common()))
    w = Counter(r["fields"]["warning"]["status"] if val(r, "warning") is None else val(r, "warning") for r in c)
    say("Warning: " + ", ".join(f"{n} {dict(looked_none='none given, says the source', not_known='not known').get(k, k)}" for k, n in w.most_common()))
    s = Counter("not known" if val(r, "seen_by") is None else " + ".join(val(r, "seen_by")) for r in c)
    say("Recorded by: " + ", ".join(f"{n} {k}" for k, n in s.most_common()))
    k = Counter(val(r, "kind") or "not known" for r in c)
    say("What fell: " + ", ".join(f"{n} {x}" for x, n in k.most_common()))
    say(f"In more than one list: {sum(len(lists_of(r)) > 1 for r in c)}")
