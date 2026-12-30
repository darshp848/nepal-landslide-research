"""The form of a record and the checks. Every refusal says in plain words what is wrong and what to do."""
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "sources" / "registry.json").read_text(encoding="utf-8"))
OPEN = {"CC0-1.0", "CC-BY-4.0", "US-public-domain", "project-own", "open-facts"}

STATUS = {
    "known": "a value is given",
    "not_known": "nobody told us; nothing follows from it",
    "looked_none": "somebody looked, or the source says so, and there was none",
    "not_applicable": "the question makes no sense for this record",
}
KIND = ("rock", "ice", "mixed", "earth")
SEEN = ("seismometer", "satellite_image", "photo", "people", "report", "slope_instrument")
HARM = ("damage", "injuries", "deaths")
WARN = ("given", "partly", "missed")
WHAT = ("collapse", "false_warning")

# name: (type, allowed or range, meaning)
FIELDS = {
    "what": ("word", WHAT, "a collapse, or a warning that rang without one"),
    "name": ("text", None, "name of the place or event"),
    "country": ("text", None, "country"),
    "lat": ("number", (-90, 90), "latitude of the source, degrees"),
    "lon": ("number", (-180, 180), "longitude of the source, degrees"),
    "place_error_km": ("number", (0, 200), "how far off the place may be"),
    "date_earliest": ("date", None, "earliest possible day or UTC time"),
    "date_latest": ("date", None, "latest possible day or UTC time"),
    "kind": ("word", KIND, "what fell; earth means soil or debris"),
    "kind_in_source": ("text", None, "wording of the source"),
    "volume_m3": ("number", (0.1, 2e10), "best volume, cubic metres"),
    "volume_low_m3": ("number", (0.01, 2e10), "lowest volume"),
    "volume_high_m3": ("number", (0.1, 2e10), "highest volume"),
    "volume_how": ("text", None, "how the volume was got"),
    "area_m2": ("number", (0.1, 1e9), "ground covered, source and path and deposit"),
    "seen_by": ("words", SEEN, "every way it is known to have been recorded"),
    "found_first_by": ("word", SEEN, "how it was noticed first"),
    "image_before": ("date", None, "last image without it"),
    "image_after": ("date", None, "first image with it"),
    "trigger": ("text", None, "trigger as the source reports it"),
    "harm": ("word", HARM, "worst harm; status looked_none means harmless"),
    "deaths": ("number", (0, 200000), "dead and missing"),
    "place_group": ("text", None, "shared by all records of one place"),
    "earlier_here": ("number", (0, 1000), "collapses in this list that surely came earlier at this place"),
    "stations_20km": ("number", (0, 5000), "open seismic stations within 20 km at that time"),
    "stations_100km": ("number", (0, 5000), "the same within 100 km"),
    "nearest_stations": ("text", None, "the nearest ones, code and km"),
    "heard_to_km": ("number", (0, 20000), "farthest seismometer known to have recorded it"),
    "warning": ("word", WARN, "was anybody warned before or while it came down"),
    "warning_lead_days": ("number", (0, 4000), "days between warning and collapse"),
    "earlier_false_warnings": ("text", None, "warnings at this place that no collapse followed"),
    "doubt": ("text", None, "what the source itself is not sure of"),
    "alarm_test": ("text", None, "what alarm rules would have done, tried afterwards on the records"),
}
MUST = ("what", "name", "lat", "lon", "date_latest")
PRIVATE = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/home/|/Users/|/root/|[\w.]+@[\w-]+\.\w+")
FORECAST = re.compile(r"about to (fall|fail|collapse)|likely to (fall|fail|collapse)|will (soon )?(fall|fail|collapse)|imminent", re.I)
TODAY = dt.date.today


def parse_date(v):
    """'2020-01-31' or '2020-01-31T12:00:00' -> (first moment, last moment) as datetimes; None if not a date"""
    try:
        if len(v) == 10:
            d = dt.datetime.strptime(v, "%Y-%m-%d")
            return d, d + dt.timedelta(1) - dt.timedelta(seconds=1)
        d = dt.datetime.strptime(v, "%Y-%m-%dT%H:%M:%S")
        return d, d
    except (ValueError, TypeError):
        return None


def val(rec, field):
    f = rec["fields"].get(field) or {}
    return f.get("value") if f.get("status") == "known" else None


def _value_problem(name, v):
    kind, rule, _ = FIELDS[name]
    if kind == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            return f"must be a plain number, not {v!r}. Write 25000, not '25 thousand' or '25,000'"
        if not rule[0] <= v <= rule[1]:
            hint = " Was the number given in millions of cubic metres?" if name.startswith("volume") and v < 1 else ""
            return f"is {v:g}, outside the possible range {rule[0]:g} to {rule[1]:g}.{hint}"
    elif kind == "date":
        if parse_date(v) is None:
            return f"must look like 2026-08-26 or 2026-08-26T02:52:10 (UTC), not {v!r}"
        d = parse_date(v)[0].date()
        if d > TODAY() + dt.timedelta(1):
            return f"is {v}, which is in the future. This list holds only what has happened"
        if d.year < 1800:
            return f"is {v}. Events before 1800 are not entered, their dates are too uncertain"
    elif kind == "word":
        if v not in rule:
            return f"is {v!r}. Choose one of: {', '.join(rule)}"
    elif kind == "words":
        if not isinstance(v, list) or not v or any(x not in rule for x in v) or len(set(v)) != len(v):
            return f"is {v!r}. Give one or more of: {', '.join(rule)}, each once"
    elif not isinstance(v, str) or not v.strip():
        return "is empty text. Write the text, or use the status not_known"
    elif len(v) > 400:
        return f"has {len(v)} letters; keep it under 400"
    return None


def check(rec):
    """-> list of plain sentences, empty when the record is fine"""
    bad = []
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{2,60}", str(rec.get("id", ""))):
        bad.append("The record needs an id of small letters, digits, dots and dashes, for example chamoli-2021.")
    fields = rec.get("fields", {})
    for n in fields:
        if n not in FIELDS:
            bad.append(f"'{n}' is not a field of this list. The fields are explained in GUIDE.md.")
    for n in FIELDS:
        f = fields.get(n)
        if f is None:
            bad.append(f"'{n}' is missing. If nobody knows, say so with the status not_known.")
            continue
        st = f.get("status")
        if st not in STATUS:
            bad.append(f"'{n}' has the status {st!r}. Choose one of: {', '.join(STATUS)}.")
            continue
        if st == "known":
            if f.get("value") is None:
                bad.append(f"'{n}' is marked known but has no value.")
                continue
            p = _value_problem(n, f["value"])
            if p:
                bad.append(f"'{n}' {p}.")
        elif f.get("value") is not None:
            bad.append(f"'{n}' has a value but the status {st}. Either it is known, or take the value out.")
        if n in MUST and st != "known":
            bad.append(f"'{n}' must be known. A record without it cannot be placed or told apart from others.")
        for g in ([f] if st in ("known", "looked_none") else []) + f.get("others", []):
            src = g.get("source")
            if not src:
                bad.append(f"'{n}' has no source. Say where it comes from; even 'nobody was harmed' needs a source.")
            elif src not in REGISTRY:
                bad.append(f"'{n}' names the source '{src}', which is not in sources/registry.json. Add it there with its licence first.")
            elif REGISTRY[src]["licence"] not in OPEN or not REGISTRY[src]["open"]:
                bad.append(f"'{n}' comes from '{src}', whose licence does not let us pass it on. Leave the value out.")
        for g in f.get("others", []):
            p = _value_problem(n, g.get("value"))
            if p:
                bad.append(f"'{n}': the differing value of another source {p}.")
        text = json.dumps(f, ensure_ascii=False)
        if PRIVATE.search(text):
            bad.append(f"'{n}' contains a private file path or an e-mail address. Take it out.")
        if FORECAST.search(text):
            bad.append(f"'{n}' speaks about a slope that is going to fall. This list records only what has already happened.")
    if bad:
        return bad
    v = lambda n: val(rec, n)
    a, b = parse_date(v("date_earliest")), parse_date(v("date_latest"))
    if a and a[0] > b[1]:
        bad.append(f"The earliest date ({v('date_earliest')}) is later than the latest date ({v('date_latest')}). Were they swapped?")
    if v("lat") == 0 and v("lon") == 0:
        bad.append("Latitude and longitude are both 0, a point in the Atlantic. The place was probably left empty.")
    lo, best, hi = v("volume_low_m3"), v("volume_m3"), v("volume_high_m3")
    known = [x for x in (lo, best, hi) if x is not None]
    if known != sorted(known):
        bad.append(f"The volumes are not in order: lowest {lo}, best {best}, highest {hi}.")
    if v("deaths") and v("harm") != "deaths":
        bad.append(f"There are {v('deaths'):g} deaths but the harm is not 'deaths'.")
    if v("harm") == "deaths" and v("deaths") == 0:
        bad.append("The harm is 'deaths' but the number of deaths is 0.")
    if v("stations_20km") is not None and v("stations_100km") is not None and v("stations_20km") > v("stations_100km"):
        bad.append("More stations within 20 km than within 100 km. One of the two is wrong.")
    x, y = parse_date(v("image_before")), parse_date(v("image_after"))
    if x and y and x[0] > y[1]:
        bad.append("The image before is later than the image after. Were they swapped?")
    if x and x[0] > b[1]:
        bad.append("The last image without the collapse is later than its latest date. One of the two is wrong.")
    if y and a and y[1] < a[0]:
        bad.append("The first image with the collapse is older than its earliest date. One of the two is wrong.")
    if v("what") == "false_warning" and (v("volume_m3") or v("harm")):
        bad.append("A false warning has no volume and no harm. If something fell, it is a collapse.")
    return bad


def check_all(recs):
    """-> {id: [sentences]} for all records with a problem"""
    out, seen = {}, set()
    for i, r in enumerate(recs):
        p = check(r)
        rid = str(r.get("id", f"record number {i + 1}"))
        if rid in seen:
            p.append(f"The id '{rid}' is used twice.")
        seen.add(rid)
        if p:
            out[rid] = p
    return out


def known(value, source, ref="", note=""):
    f = {"status": "known", "value": value, "source": source}
    if ref:
        f["ref"] = str(ref)
    if note:
        f["note"] = note
    return f


def none(source, ref="", note=""):
    f = known(None, source, ref, note)
    f["status"] = "looked_none"
    del f["value"]
    return f


def blank(note=""):
    return {"status": "not_known", "note": note} if note else {"status": "not_known"}


def record(rid, fields):
    """Fills what is not given with not_known, in the fixed order."""
    return {"id": rid, "fields": {n: fields.get(n) or blank() for n in FIELDS} | {n: f for n, f in fields.items() if n not in FIELDS}}
