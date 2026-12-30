"""Ways in and out. JSON lines is the master; the long CSV and the GeoJSON carry everything and read back the same."""
import csv
import io
import json

from .model import FIELDS

COLUMNS = ["record", "field", "status", "value", "source", "ref", "note", "place_in_list"]


class Unreadable(Exception):
    """The file cannot be read as a list of values; the text says why in plain words."""


def dumps(recs):
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in recs)


def loads(text):
    return [json.loads(x) for x in text.split("\n") if x.strip()]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return loads(f.read())


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _cell(v):
    return "" if v is None else json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v


def _uncell(field, s):
    if s == "":
        return None
    kind = FIELDS[field][0] if field in FIELDS else "text"
    if kind == "number":
        try:
            return json.loads(s)
        except ValueError:
            return s
    if kind == "words":
        try:
            return json.loads(s) if s.startswith("[") else [x.strip() for x in s.split(";")]
        except ValueError:
            return s
    return s


def to_csv(recs):
    """One line per value. place_in_list 0 is the chosen value, 1, 2 ... are differing values of other sources."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in recs:
        for n, f in r["fields"].items():
            for i, g in enumerate([f] + f.get("others", [])):
                w.writerow([r["id"], n, g.get("status", ""), _cell(g.get("value")), g.get("source", ""), g.get("ref", ""), g.get("note", ""), i])
    return out.getvalue()


def from_csv(text):
    lines = text.splitlines()
    if not lines or not text.strip():
        raise Unreadable("The file is empty.")
    sep = ";" if lines[0].count(";") > lines[0].count(",") else ","  # some spreadsheets write semicolons
    rows = csv.DictReader(io.StringIO(text), delimiter=sep)
    lack = [c for c in ("record", "field", "status", "value", "source") if c not in (rows.fieldnames or [])]
    if lack:
        raise Unreadable(f"The first line must name the columns. Missing: {', '.join(lack)}. Copy the first line of examples/one_collapse.csv.")
    recs = {}
    for row in rows:
        n = rows.line_num
        rid, field, place = ((row.get(k) or "").strip() for k in ("record", "field", "place_in_list"))
        if not any(v for k, v in row.items() if k):
            continue
        if None in row or None in row.values():
            raise Unreadable(f"Line {n} has more or fewer columns than the first line. Text with a comma in it needs quotation marks around it.")
        if not rid or not field:
            raise Unreadable(f"Line {n} has no record or no field name.")
        if place and not place.isdigit():
            raise Unreadable(f"Line {n}: place_in_list must be 0, 1, 2 ... or empty, not '{place}'.")
        fields = recs.setdefault(rid, {})
        g = {}
        if row["status"]:
            g["status"] = row["status"].strip()
        v = _uncell(field, row["value"])
        if v is not None:
            g["value"] = v
        for k in ("source", "ref", "note"):
            if row.get(k):
                g[k] = row[k]
        if int(place or 0) == 0:
            if field in fields:
                raise Unreadable(f"Line {n} gives '{field}' of {rid} a second time. A differing value of another source gets place_in_list 1.")
            fields[field] = g
        elif field not in fields:
            raise Unreadable(f"Line {n} gives a differing value for '{field}', but the chosen value has to come first.")
        else:
            fields[field].setdefault("others", []).append(g)
    if not recs:
        raise Unreadable("The file has a first line but no values under it.")
    return [{"id": i, "fields": f} for i, f in recs.items()]


def to_geojson(recs):
    feats = [{"type": "Feature", "id": r["id"], "geometry": {"type": "Point", "coordinates": [r["fields"]["lon"]["value"], r["fields"]["lat"]["value"]]},
              "properties": {n: f.get("value") for n, f in r["fields"].items() if f["status"] == "known"} | {"record": r["fields"]}} for r in recs]
    return ('{"type":"FeatureCollection","features":[\n'
            + ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats) + "\n]}\n")


def from_geojson(text):
    return [{"id": f["id"], "fields": f["properties"]["record"]} for f in json.loads(text)["features"]]


def to_table(recs):
    """One line per record, for people and spreadsheets. Shows '?' for not known and 'none' for looked and found nothing.
    Sources and differing values are only in the long CSV."""
    mark = {"not_known": "?", "looked_none": "none", "not_applicable": "-"}
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["id", *FIELDS, "sources"])
    for r in recs:
        row = [r["id"]]
        for n in FIELDS:
            f = r["fields"][n]
            v = f.get("value")
            row.append(mark.get(f["status"]) or ("; ".join(v) if isinstance(v, list) else v))
        src = sorted({g["source"] for f in r["fields"].values() for g in [f] + f.get("others", []) if g.get("source")})
        w.writerow(row + ["; ".join(src)])
    return out.getvalue()
