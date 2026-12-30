"""What we can give back to the lists we drew on: additions by their own row numbers, faults we met, events they do not hold."""
import csv

from . import build
from .ask import lists_of
from .model import parse_date, val

HOME = {"gf": "glacier-failures", "usgs": "usgs-seismogenic"}


def table(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def ref_in(r, source):
    """The row of one source inside a joined record."""
    for n in ("date_latest", "lat", "name", "kind_in_source"):
        f = r["fields"][n]
        for g in [f] + f.get("others", []):
            if g.get("source") == source and g.get("ref"):
                return g["ref"]
    return None


def write(recs, out):
    out.mkdir(parents=True, exist_ok=True)
    add = ["stations_20km", "stations_100km", "nearest_stations", "seen_by", "heard_to_km", "harm", "deaths", "warning", "warning_lead_days", "earlier_false_warnings", "alarm_test",
           "image_before", "image_after"]

    def cell(r, n, own):
        f = r["fields"][n]
        if f.get("source") == own or f["status"] in ("not_known", "not_applicable"):
            return ""
        if f["status"] == "looked_none":
            return "none"
        return "; ".join(f["value"]) if isinstance(f["value"], list) else f["value"]
    for short, source in HOME.items():
        rows = []
        for r in recs:
            ref = ref_in(r, source)
            if ref:
                also = [f"{s}: {ref_in(r, s)}" for s in sorted(lists_of(r) - {source}) if ref_in(r, s)]
                time = val(r, "date_latest") if len(val(r, "date_latest")) > 10 and source != "usgs-seismogenic" else ""
                rows.append([ref, "; ".join(also), time] + [cell(r, n, source) for n in add])
        table(out / f"{source}_additions.csv", ["their_row", "same_event_in", "time_utc"] + add, rows)
    gf = build.table("glacier_failures.csv")
    faults = [[f"sheet {x['sheet']}, row {x['row']}", x["event_name"], "date", x["date_note"], x["date_raw"],
               f"{x['date_earliest'] or '?'} to {x['date_latest'] or '?'}"] for x in gf
              if any(w in x["date_note"] for w in ("source", "no date"))]
    remarks = build.pairs_file(build.SRC / "remarks_for_lists.csv")
    for source, more in (("glacier-failures", faults), ("usgs-seismogenic", [])):
        table(out / f"{source}_please-check.csv", ["their_row", "event", "what", "remark", "in_the_file", "read_here_as"],
              [[x["their_row"], x["event"], x["what"], x["remark"], "", ""] for x in remarks if x["list"] == source] + more)
    head = ["id", "name", "country", "lat", "lon", "date_earliest", "date_latest", "kind", "volume_m3", "area_m2", "source", "licence_and_credit"]

    def line(r):
        s = r["fields"]["date_latest"]["source"]
        reg = build.json.loads((build.SRC / "registry.json").read_text())[s]
        return [r["id"]] + [val(r, n) for n in head[1:10]] + [s, f"{reg['licence']}; {reg['credit']}; {reg['link']}"]
    c = [r for r in recs if val(r, "what") == "collapse"]
    table(out / "glacier-failures_not-in-their-list.csv", head,
          [line(r) for r in c if val(r, "kind") in ("ice", "mixed") and "glacier-failures" not in lists_of(r) and parse_date(val(r, "date_latest"))[0].year >= 1900])
    table(out / "usgs-seismogenic_not-in-their-list.csv", head,
          [line(r) for r in c if "seismometer" in (val(r, "seen_by") or []) and "usgs-seismogenic" not in lists_of(r)])
