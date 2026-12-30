"""Source tables -> records. `python3 cdb.py build` writes data/records.jsonl and the lists of what was left out and joined."""
import calendar
import csv
import datetime as dt
import json
import re
from collections import Counter, defaultdict

from . import doubles, files, stations
from .model import FORECAST, ROOT, blank, check_all, known, none, parse_date, record, val

SRC, DATA = ROOT / "sources", ROOT / "data"
REPO = ROOT.parent
LAND = {"US": "United States", "CA": "Canada", "CH": "Switzerland", "FR": "France", "AT": "Austria", "IT": "Italy", "GL": "Greenland",
        "ID": "Indonesia", "TW": "Taiwan", "CN": "China", "IN": "India", "IS": "Iceland", "GE": "Georgia", "CL": "Chile", "PK": "Pakistan",
        "NZ": "New Zealand", "MS": "Montserrat", "TR": "Turkey", "MP": "Northern Mariana Islands", "Ind & Chi": "India and China",
        "Pak & Ind": "Pakistan and India"}
MONTH = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}


def table(name):
    with open(SRC / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(s):
    if s in ("", None):
        return None
    x = float(s)
    return int(x) if x == int(x) and abs(x) < 1e15 else x


def sig(x, n=6):
    x = float(f"{x:.{n}g}")
    return int(x) if x == int(x) else x


def country(c):
    return LAND.get(c, "United States" if c.endswith("USA") else c.split(", ")[-1])


class Draft:
    """One source row on its way to a record."""

    def __init__(self, rid, source, ref):
        self.id, self.source, self.ref, self.f = rid, source, ref, {}

    def put(self, field, value, note="", source=None, ref=None):
        if value not in (None, "", []):
            self.f[field] = known(value, source or self.source, self.ref if ref is None else ref, note)
        return self

    def none(self, field, note="", source=None, ref=None):
        self.f[field] = none(source or self.source, self.ref if ref is None else ref, note)
        return self

    def blank(self, field, note):
        self.f[field] = blank(note)
        return self

    def done(self):
        return record(self.id, self.f)


# --- one reader per source: each returns records and appends (source, row, name, reason) to left --------------------
def kind_usgs(t):
    t = t.lower()
    if re.fullmatch(r"landslide(, debris flow)?", t):
        return None
    ice, rock = "ice" in t, "rock" in t or "flank" in t
    if ice and (rock or "debris" in t):
        return "mixed"
    return "ice" if ice else "rock" if rock else "earth"


NOT_A_COLLAPSE = {"debris flow": "debris flow without a named collapse", "outburst flood": "flood", "lahar": "volcanic mudflow",
                  "iceberg": "iceberg calving", "flume": "laboratory test", "mine": "mine collapse", "submarine": "under water",
                  "dam failure": "dam failure"}


def usgs(left):
    out = []
    for r in table("usgs_seismogenic.csv"):
        t = r["type"].lower()
        why = None
        if t.startswith("snow avalanche"):
            why = "snow avalanche"
        elif not re.search("rock|ice (fall|avalanche)|landslide|debris (avalanche|slide|fall)|flank|ice and", t) or "submarine" in t:
            why = next((v for k, v in NOT_A_COLLAPSE.items() if k in t), "other")
        if why:
            left.append(("usgs-seismogenic", r["eid"], r["name"], why))
            continue
        d = Draft(f"usgs-{r['eid']}", "usgs-seismogenic", f"event {r['eid']}")
        when = r["start"].replace(" ", "T")
        d.put("name", r["name"]).put("country", country(r["country"])).put("lat", num(r["lat"])).put("lon", num(r["lon"]))
        if r["loc_uncert_km"] and float(r["loc_uncert_km"]) > 0:
            d.put("place_error_km", num(r["loc_uncert_km"]))
        elif r["loc_uncert_km"]:
            d.blank("place_error_km", "the source writes 0, meaning a mapped place; no error is stated")
        d.put("date_earliest", when, "start of the ground shaking, UTC").put("date_latest", when, "start of the ground shaking, UTC")
        d.put("kind", kind_usgs(t)).put("kind_in_source", r["type"])
        d.put("volume_m3", num(r["volume"])).put("volume_low_m3", num(r["volume_low"])).put("volume_high_m3", num(r["volume_high"]))
        d.put("area_m2", num(r["area_m2"]))
        q = int(r["other_data_quality"])
        seen = ["seismometer"] + {1: [], 2: ["photo"], 3: ["report"], 4: ["satellite_image"], 5: ["report"]}[q]
        d.put("seen_by", seen, f"quality class {q} of the source")
        if q == 1:
            d.put("found_first_by", "seismometer", "quality class 1: seismic detection, no visual documentation")
        d.put("heard_to_km", round(num(r["heard_to_km"]), 1) if r["heard_to_km"] else None, "largest of the source's four frequency bands")
        out.append(d.done())
    return out


def glacier(left):
    out, used = [], Counter()
    short = {"Europe": "eu", "Asia": "as", "North America": "na", "South America and New Zealand": "sn"}
    for r in table("glacier_failures.csv"):
        ref = f"sheet {r['sheet']}, row {r['row']}, {r['event_name']}"
        if not r["date_latest"]:
            left.append(("glacier-failures", f"{r['sheet']} {r['row']}", r["event_name"], "no date in the source"))
            continue
        d = Draft(f"gf-{short[r['sheet']]}-{r['row']}", "glacier-failures", ref)
        d.put("name", r["event_name"]).put("country", country(r["country"])).put("lat", num(r["lat"])).put("lon", num(r["lon"]))
        d.put("date_earliest", r["date_earliest"], r["date_note"]).put("date_latest", r["date_latest"], r["date_note"])
        t = r["hazard_type"].lower()
        d.put("kind", "mixed" if "rock" in t else "ice").put("kind_in_source", r["hazard_type"])
        for col, words in (("total_volume", "total volume"), ("initial_volume", "initial volume")):
            if r[col] and float(r[col]) > 0:
                d.put("volume_m3", sig(float(r[col]) * 1e6), f"{words}; the source writes m3 but its numbers are millions of m3")
                break
        if r["triggers"] and "not mentioned" not in r["triggers"].lower():
            d.put("trigger", r["triggers"][:400])
        if r["harm"] == "none":
            d.none("harm", "the source says that nothing was damaged or nobody hurt")
        else:
            d.put("harm", r["harm"], "read from the source's impact text")
        if r["deaths"]:
            d.put("deaths", num(r["deaths"]))
        d.put("doubt", r["doubt"], "the makers of the list say they are not sure of this")
        out.append(d.done())
    return out


def hma_dates(text):
    """'Sep 2007/Jul 2010' -> [(earliest, latest, note)]; words like Prehistoric give nothing"""
    out = []

    def month(m, y):
        m = MONTH[m.lower()[:3]]
        return f"{y}-{m:02d}-01", f"{y}-{m:02d}-{calendar.monthrange(int(y), m)[1]}"
    for p in text.split("/"):
        p = p.strip()
        note = "the source puts a question mark" if "(?)" in p else ""
        p = p.replace("(?)", "").strip()
        if m := re.fullmatch(r"([A-Z][a-z]{2}) (\d{4}) ~ ([A-Z][a-z]{2}) (\d{4})", p):
            out.append((month(m[1], m[2])[0], month(m[3], m[4])[1], note))
        elif m := re.fullmatch(r"([A-Z][a-z]{2}) or ([A-Z][a-z]{2}) (\d{4})", p):
            out.append((month(m[1], m[3])[0], month(m[2], m[3])[1], note))
        elif m := re.fullmatch(r"([A-Z][a-z]{2}) and ([A-Z][a-z]{2}) (\d{4})", p):
            out += [(*month(m[1], m[3]), note), (*month(m[2], m[3]), note)]
        elif m := re.fullmatch(r"([A-Z][a-z]{2}) (\d{4})", p):
            out.append((*month(m[1], m[2]), note))
        elif m := re.fullmatch(r"(\d{4})(?:(?:~| or )(\d{4}))?", p):
            out.append((f"{m[1]}-01-01", f"{m[2] or m[1]}-12-31", note))
    return out


def hma(left):
    out = []
    for r in table("hma_rock_ice.csv"):
        ds = hma_dates(r["date"])
        if not ds:
            left.append(("hma-rock-ice", r["row"], r["location"], f"no usable date ({r['date']})"))
            continue
        for i, (a, b, note) in enumerate(ds):
            many = "the source gives one value for several dates" if len(ds) > 1 or "/" in r["date"] else ""
            d = Draft(f"hma-{r['row']}" + (f"-{i + 1}" if len(ds) > 1 else ""), "hma-rock-ice", f"table row {r['row']}, ID {r['id']}, {r['date']}")
            d.put("name", r["location"][:120]).put("country", country(r["country"])).put("lat", num(r["lat"])).put("lon", num(r["lon"]))
            d.put("date_earliest", a, note).put("date_latest", b, note)
            t = r["type"].lower()
            d.put("kind", "mixed" if "rock-ice" in t else "ice" if t.startswith("ice") else "rock").put("kind_in_source", r["type"])
            v = [float(x) * 1e6 for x in re.findall(r"[\d.]+", r["volume_Mm3"])]
            if many and v:
                d.blank("volume_m3", many)
            elif len(v) == 2:
                d.put("volume_low_m3", sig(v[0])).put("volume_high_m3", sig(v[1]))
            elif v:
                d.put("volume_m3", sig(v[0]))
            if r["trigger"] not in ("", "None") and not many:
                d.put("trigger", r["trigger"][:400])
            if many and (r["casualty"] not in ("", "None") or r["damage"]):
                d.blank("harm", many)
            elif re.fullmatch(r"\d+", r["casualty"]):
                d.put("harm", "deaths", "the source counts casualties").put("deaths", int(r["casualty"]), "the source counts casualties")
            elif r["damage"].startswith("Affected"):
                d.blank("harm", f"the source says only: {r['damage']}")
            elif r["damage"]:
                d.put("harm", "damage", f"the source says: {r['damage']}")
            out.append(d.done())
    return out


def us_date(t):
    m, d, y = map(int, t.split("/"))
    return str(dt.date(y if y > 99 else 1900 + y if y > 30 else 2000 + y, m, d))


def _alaska(d, r, a, b, exact):
    d.put("country", "United States").put("lat", round(float(r["lat"]), 6)).put("lon", round(float(r["lon"]), 6))
    d.put("kind", "rock", "the list holds only rock avalanches").put("kind_in_source", "rock avalanche")
    d.put("area_m2", sig(float(r["area_km2"]) * 1e6))
    if exact:
        d.put("date_earliest", exact, "exact day given by the source").put("date_latest", exact, "exact day given by the source")
    else:
        d.put("date_earliest", a, "last image without it").put("date_latest", b, "first image with it")
    if a and a != b:
        d.put("image_before", a)
    if b and not (exact and a == b):
        d.put("image_after", b)


def saint_elias(left):
    out = []
    for r in table("saint_elias.csv"):
        d = Draft(f"stelias-{r['ra']}", "saint-elias", f"RA {r['ra']}")
        p = [us_date(x) for x in r["event_date"].split("-")]
        d.put("name", f"Saint Elias Mountains, rock avalanche {r['ra']}")
        _alaska(d, r, p[0], p[-1], p[0] if len(p) == 1 else None)
        if len(p) == 1:  # no image dates given then
            d.f.pop("image_after", None)
        d.put("place_error_km", 0.15, "accuracy of the headscarp position given in the paper to the list", ref="10.3389/feart.2020.00293")
        known_otherwise = r["seismic_note"] or r["exact_date_note"]
        d.put("seen_by", ["satellite_image"] + (["seismometer"] if r["seismic_note"] else ["report"] if known_otherwise else []),
              "the list was made from Landsat images")
        if not known_otherwise:
            d.put("found_first_by", "satellite_image", "the list was made from Landsat images")
        out.append(d.done())
    return out


def glacier_bay(left):
    out = []
    for r in table("glacier_bay.csv"):
        d = Draft(f"glacierbay-{r['objectid']}", "glacier-bay", f"OBJECTID {r['objectid']}")
        d.put("name", f"Glacier Bay, rock avalanche {r['rock_avalanche_id']}")
        t, exact = r["event_date"], us_date(r["actual_date"]) if r["actual_date"] else None
        a, b = (None, us_date(t.split()[1])) if t.startswith("Pre ") else map(us_date, t.split("-"))
        _alaska(d, r, a, b, exact)
        d.put("seen_by", ["satellite_image"] + (["report"] if exact else []), "the list was made from Landsat images")
        if not exact:
            d.put("found_first_by", "satellite_image", "the list was made from Landsat images")
        out.append(d.done())
    return out


def chugach(left):
    out = []
    for r in table("chugach.csv"):
        d = Draft(f"chugach-{r['fid']}", "chugach", f"FID {r['fid']}")
        d.put("name", f"Chugach Mountains, rock avalanche {r['fid']}")
        _alaska(d, r, r["latest_absence"], r["earliest_occurrence"], r["event_date"] or None)
        d.put("seen_by", ["satellite_image"] + (["seismometer"] if r["seismic_note"] else []), "the list was made from Landsat images")
        if not r["seismic_note"]:
            d.put("found_first_by", "satellite_image", "the list was made from Landsat images")
        out.append(d.done())
    return out


def comcat(left):
    out = []
    for r in table("comcat.csv"):
        d = Draft(f"comcat-{r['id']}", "comcat", r["id"])
        d.put("name", r["place"])
        c = r["place"].split(", ")[-1]
        d.put("country", {"Alaska": "United States", "California": "United States", "CA": "United States", "Colorado": "United States",
                          "eastern Greenland": "Greenland"}.get(c, c))
        d.put("lat", num(r["lat"])).put("lon", num(r["lon"])).put("place_error_km", num(r["horizontal_error_km"]), "horizontal error of the seismic location")
        d.put("date_earliest", r["time"], "UTC").put("date_latest", r["time"], "UTC").put("kind_in_source", r["type"])
        d.put("seen_by", ["seismometer"])
        out.append(d.done())
    return out


def sedongpu(left):
    """Nine confirmed collapses and three false rings of one alarm station in 2022 (table S1, figures 6 and S9 of the paper)."""
    out = []
    days = "2022-05-14 2022-07-01 2022-08-07 2022-08-11 2022-09-09 2022-09-19 2022-09-24 2022-10-20 2022-11-02".split()
    for day, what in [(x, "collapse") for x in days] + [(x, "false_warning") for x in ("2022-06-02", "2022-10-01", "2022-11-10")]:
        d = Draft(f"sedongpu-{day}", "sedongpu-2022", "table S1, figure 6" if what == "collapse" else "section 5.1, figure 6")
        d.put("what", what).put("name", "Sedongpu valley, alarm station").put("country", "China").put("date_earliest", day, "local day").put("date_latest", day, "local day")
        d.put("lat", 29.77, "position of the alarm station in the valley, table 1").put("lon", 94.92, "position of the alarm station in the valley, table 1")
        d.put("place_error_km", 6, "our estimate: the collapses came from the ridge above the station", "calculated", "")
        if what == "collapse":
            d.put("kind", "mixed").put("kind_in_source", "ice-rock collapse").put("seen_by", ["seismometer", "photo"], "geophone in the valley, checked with cameras")
            d.put("found_first_by", "seismometer", "the geophone rang")
            d.put("warning", "given", "the geophone crossed its threshold and called two experts, who checked before passing it on")
        else:
            d.put("trigger", {"2022-11-10": "Mw 5.6 earthquake"}.get(day, "abnormally short signal, possible noise"), "what made the alarm ring")
            for n in ("kind", "volume_m3", "volume_low_m3", "volume_high_m3", "area_m2", "harm", "deaths", "warning_lead_days", "image_before", "image_after"):
                d.f[n] = {"status": "not_applicable"}
        out.append(d.done())
    return out


# --- the project's own table of cases: only what was read in a named paper, never what was recalled --------------------
def _basis(row, key):
    """-> the paper a value was read in, or None if it was recalled, came from a search page or has no stated paper"""
    b = json.loads(row["field_basis"]).get(key, "")
    if not b or re.search("recalled|search|C:/|same ", b):
        return None
    m = re.search(r"10\.\d{4,}/[^\s;|)]+|https?://[^\s;|)]+", b)
    return m.group() if m else None


NOT_OF_ONE = {("joffre_peak_2019", "volume_m3"), ("joffre_peak_2019", "trigger"),  # these add up or mix two collapses
              ("weisshorn_2005", "volume_m3"), ("grandes_jorasses_2014", "volume_m3")}


def project_cases(recs, left, links):
    """Adds warnings, deaths, triggers and volumes to records that already exist; links.csv says which."""
    by = {r["id"]: r for r in recs}
    rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data/forecast/catalogue.csv", encoding="utf-8"))}
    for row in rows.values():
        if row["label_failed"] != "1":
            left.append(("project-cases", "", "not named here on purpose", "a slope that has not fallen"))
            continue
        target = by.get(links.get(row["id"]))
        if target is None:
            left.append(("project-cases", row["id"], row["name"], "its coordinates have no source, and no other list holds it"))
            continue
        d = Draft("x", "project-cases", "")
        paper = _basis(row, "warning_issued") or (_basis(row, "evacuation") if row["warning_issued"] == "yes" else None)
        w = row["warning_issued"]
        silent = re.search("described|inferred", json.loads(row["field_basis"]).get("warning_issued", ""))
        if row["id"] == "sedongpu_2021":
            d.blank("warning", "the paper reports a detection only after the collapse, by the dammed river")
        elif paper and w == "no" and silent:
            d.blank("warning", f"the paper describes no warning, which does not prove that there was none ({row['id']}; {paper})")
        elif paper and w == "no":
            d.none("warning", "the paper says there was none", ref=f"{row['id']}; {paper}")
        elif paper and w in ("yes", "partial"):
            d.put("warning", {"yes": "given", "partial": "partly"}[w], "" if FORECAST.search(row["evacuation"]) else row["evacuation"][:250], ref=f"{row['id']}; {paper}")
        for theirs, ours in (("warning_lead_time_days", "warning_lead_days"), ("fatalities", "deaths"), ("volume_m3", "volume_m3"), ("trigger", "trigger")):
            p = _basis(row, theirs)
            if (row["id"], ours) in NOT_OF_ONE:
                continue
            if p and row[theirs] != "":
                v = row[theirs] if ours == "trigger" else num(row[theirs])
                if ours == "warning_lead_days" and w != "yes":
                    continue
                d.put(ours, v[:400] if ours == "trigger" else v, row["volume_note"][:200] if ours == "volume_m3" else "", ref=f"{row['id']}; {p}")
        if "deaths" in d.f and d.f["deaths"]["value"] > 0:
            d.put("harm", "deaths", ref=d.f["deaths"]["ref"])
        t = re.sub(r"\s*See \w+ for[^.]*\.", "", row["false_alarms_before"])  # no pointers to slopes that still stand
        p = _basis(row, "false_alarms_before")
        if p and t:
            d.put("earlier_false_warnings", t[:400], ref=f"{row['id']}; {p}")
        merge_into(target, {"fields": d.f}, prefer_new=False)


def nepal_2026(recs):
    by = {r["id"]: r for r in recs}
    r = by["comcat-us7000tbwb"]
    d = Draft("x", "project-event", "docs/notes/event.md")
    d.put("name", "Tsangbu Ri (Langtang Lirung massif), Nepal").put("lat", 28.288, "five mapped positions agree within the scar").put("lon", 85.527)
    d.put("place_error_km", 0.5, "our estimate from the mapped positions").put("kind", "mixed", "rock and ice")
    d.put("volume_m3", 100000000).put("volume_low_m3", 78000000, "lowest value from images").put("volume_high_m3", 132000000, "highest value from images")
    d.put("volume_how", "images; other methods gave 27 to 492 million m3").put("seen_by", ["seismometer", "satellite_image", "people"])
    d.put("harm", "deaths").put("deaths", 4027, "reported by Nepal by 3 December 2026", ref="docs/FINDINGS.md")
    d.put("warning", "missed", "first public message 38 to 39 minutes after the collapse; the flow reached the border in about 7.7 minutes")
    d.none("trigger", "none established", ref="data/forecast/catalogue.csv, langtang_lirung_2026")
    merge_into(r, {"fields": d.f}, prefer_new=True)
    r = by["comcat-us6000u1j7"]
    d = Draft("x", "project-event", "data/forecast/catalogue.csv, chamar_budhi_gandaki_2026")
    d.put("name", "Chamar, Budhi Gandaki, Nepal").put("lat", 28.5336).put("lon", 84.9345)
    d.put("volume_low_m3", 6000000).put("volume_high_m3", 21000000)
    merge_into(r, {"fields": d.f}, prefer_new=True)
    r["fields"]["place_error_km"] = blank("not stated for this position; the seismic position was good to 25.3 km")


def alarm_tests(recs):
    by = {r["id"]: r for r in recs}
    n = 0
    for c in csv.DictReader(open(REPO / "data/results/notquake/cases.csv", encoding="utf-8")):
        m = re.search(r"P90VGCSK, event (\d+)", c["source"]) or re.search(r"\(USGS (\w+)\)", c["place"])
        r = by.get(("usgs-" if m and m[1].isdigit() else "comcat-") + m[1]) if m else None
        if r is None or c["tested"] != "yes":
            continue
        rules = [("frozen rule", c["second_rule_result"]), ("lower limit", c["low_limit_result"]), ("slow waves only", c["result_rival"]), ("rule C", c["rule_c_result"])]
        text = "; ".join(f"{a}: {'caught' if b == 'caught' else 'missed'}" for a, b in rules)
        r["fields"]["alarm_test"] = known(text, "project-alarm-test", f"case {c['case']}", f"nearest usable station {c['near_station']}, {c['near_station_km']} km")
        n += 1
    return n


# --- joining -------------------------------------------------------------------------------------------------------
ORDER = ["usgs-seismogenic", "saint-elias", "chugach", "glacier-bay", "glacier-failures", "hma-rock-ice", "sedongpu-2022", "comcat"]
SETS = (("lat", "lon", "place_error_km"), ("date_earliest", "date_latest"), ("volume_m3", "volume_low_m3", "volume_high_m3"))
RANK = {"damage": 1, "injuries": 2, "deaths": 3}


def merge_into(a, b, prefer_new):
    """Puts what b knows into a. Where both know and differ, both stay; nothing is overwritten."""
    fa, fb = a["fields"], b["fields"]
    for n, new in fb.items():
        if new["status"] in ("not_known", "not_applicable"):
            if new.get("note") and fa.get(n) == blank():
                fa[n] = dict(new)
            continue
        old = fa.get(n) or blank()
        if old["status"] in ("not_known", "not_applicable"):
            fa[n] = json.loads(json.dumps(new))
            continue
        if n == "seen_by":
            both = [x for x in old["value"] + new["value"]]
            both = list(dict.fromkeys(both))
            if both != old["value"]:
                old["value"] = both
                old["note"] = (old.get("note", "") + f"; joined with {new['source']}").strip("; ")
            continue
        first, second = (new, old) if prefer_new or (n == "harm" and RANK.get(new.get("value"), 0) > RANK.get(old.get("value"), 0)) else (old, new)
        first = json.loads(json.dumps(first))
        rest = first.pop("others", []) + [{k: v for k, v in second.items() if k not in ("others", "status")}] + second.get("others", [])
        rest = [g for g in rest if g.get("value") is not None and g["value"] != first.get("value")]
        if rest:
            first["others"] = rest
        fa[n] = first


def consistent(r):
    """Keeps a volume range only if it holds the chosen volume, and image dates only if they fit the chosen dates."""
    f = r["fields"]
    v = val(r, "volume_m3")
    if v is not None:
        for n, wrong in (("volume_low_m3", lambda x: x > v), ("volume_high_m3", lambda x: x < v)):
            if val(r, n) is not None and wrong(val(r, n)):
                f[n] = blank(f"{f[n]['source']} gives {val(r, n):g}, which does not fit the volume chosen here")
    if val(r, "found_first_by") == "satellite_image" and "seismometer" in (val(r, "seen_by") or []):
        f["found_first_by"] = blank("in a satellite list and in a seismic list; which came first is not stated")
    return r


def join(recs, decisions, left):
    """Joins only what a person decided (sources/decisions.csv). Pairs nobody has judged yet are returned for that purpose.
    The finder alone is not trusted: it failed its mark for pairs that are close in place and time."""
    home = {r["id"]: r["fields"]["date_latest"]["source"] for r in recs}
    by = {r["id"]: r for r in recs}
    ask = [(c, a, b) for c, a, b in doubles.find(recs, doubles.SETTINGS["ask"]) if home[a] != home[b] and (a, b) not in decisions]
    gone = {x["record"]: x["reason"] for x in pairs_file(SRC / "leave_out.csv")}
    for x, why in gone.items():
        left.append((home[x], by[x]["fields"]["date_latest"].get("ref", ""), val(by[x], "name"), why))
    ask = [p for p in ask if p[1] not in gone and p[2] not in gone]
    group = {i: {i} for i in by}
    for (a, b), d in decisions.items():
        if d[0] == "same":
            if {home[x] for x in group[a]} & {home[x] for x in group[b]}:
                raise SystemExit(f"decisions.csv joins {a} and {b}, but that would put two entries of one list together.")
            g = group[a] | group[b]
            for x in g:
                group[x] = g
    out, done, where = [], set(gone), {}
    for r in recs:
        if r["id"] in done:
            continue
        g = sorted(group[r["id"]], key=lambda x: ORDER.index(home[x]))
        done |= group[r["id"]]
        first = by[g[0]]
        for x in g:
            where[x] = g[0]
            if x != g[0]:
                merge_sets(first, by[x])
        out.append(first)
    return out, ask, where


def span(r):
    a, b = parse_date(val(r, "date_earliest")), parse_date(val(r, "date_latest"))
    return (b[1] - a[0]).total_seconds() if a else 1e12


def merge_sets(a, b):
    """Place, date and volume are taken as whole sets from one source, so that no mixture arises that nobody reported."""
    better_date = span(b) < span(a)
    for names in SETS:
        new = {"fields": {n: b["fields"][n] for n in names}}
        if names[0] == "date_earliest":
            merge_into(a, new, better_date)
        elif names[0] == "volume_m3" and all(val(a, n) is None for n in names) or names[0] == "lat":
            keep = a["fields"]["place_error_km"]
            merge_into(a, new, False)
            if names[0] == "lat":
                a["fields"]["place_error_km"] = keep  # the error belongs to the chosen place
        else:
            merge_into(a, {"fields": {"volume_m3": b["fields"]["volume_m3"]}}, False)
    skip = {n for s in SETS for n in s}
    merge_into(a, {"fields": {n: f for n, f in b["fields"].items() if n not in skip}}, False)


# --- values calculated here --------------------------------------------------------------------------------------------
def correct(recs):
    """Values we changed or marked by hand, each with its reason (sources/corrections.csv). The source's value stays under others."""
    by = {r["id"]: r for r in recs}
    for c in pairs_file(SRC / "corrections.csv"):
        f = by[c["record"]]["fields"]
        old = f.get(c["field"], blank())
        new = known(files._uncell(c["field"], c["value"]), c["source"], c["ref"], c["note"])
        if old["status"] == "known" and old["value"] != new["value"]:
            new["others"] = [{k: v for k, v in old.items() if k not in ("status", "others")}] + old.get("others", [])
        f[c["field"]] = new


def places(recs, flat=None):
    """Groups collapses that came from one spot. Two places count as one if they are no farther apart than their two errors
    together (at least 150 m each, the accuracy the Saint Elias survey used for the same purpose; at most max_km), or than flat."""
    s = doubles.SETTINGS["same_place"]

    def err(r):
        return max(s["least_error_km"], val(r, "place_error_km") or 0)
    ok = [r for r in recs if val(r, "what") == "collapse" and (val(r, "place_error_km") or 0) <= s["too_vague_km"]]
    ok.sort(key=lambda r: (parse_date(val(r, "date_latest"))[1], r["id"]))
    centres, cells = [], defaultdict(list)
    for r in ok:
        la, lo = val(r, "lat"), val(r, "lon")
        best = None
        for i in range(-1, 2):
            for j in range(-2, 3):
                for k in cells[round(la * 50) + i, round(lo * 25) + j]:
                    c = centres[k][0]
                    d = stations.km(la, lo, val(c, "lat"), val(c, "lon"))
                    if d <= (flat or min(err(r) + err(c), s["max_km"])) and (best is None or d < best[0]):
                        best = (d, k)
        if best:
            centres[best[1]].append(r)
        else:
            cells[round(la * 50), round(lo * 25)].append(len(centres))
            centres.append([r])
    return centres


def before(r, group):
    """Members of the group that surely came earlier."""
    start = parse_date(val(r, "date_earliest"))
    return [x for x in group if x is not r and start and parse_date(val(x, "date_latest"))[1] < start[0]]


def calculate(recs, settings):
    r1, r2 = settings["stations"]["near_km"], settings["stations"]["list_km"]
    for r in recs:
        f = r["fields"]
        if val(r, "date_earliest") is None:
            for n in ("stations_20km", "stations_100km", "nearest_stations"):
                f[n] = blank("no earliest date, so the stations of that time cannot be listed")
            continue
        got = stations.near(val(r, "lat"), val(r, "lon"), val(r, "date_earliest"), val(r, "date_latest"), r2)
        note = "listed as open on at least one of the possible days"
        for n, k in (("stations_20km", sum(d <= r1 for d, _ in got)), ("stations_100km", len(got))):
            f[n] = known(k, "station-lists", "", note) if k else none("station-lists", "", "no open station listed for that time")
        f["nearest_stations"] = (known("; ".join(f"{c} {d}" for d, c in got[:5]), "station-lists", "", note) if got
                                 else none("station-lists", "", "no open station listed for that time"))
    for g in places(recs):
        for r in g:
            f = r["fields"]
            earlier = before(r, g)
            note = "same spot within the errors of the places"
            if len(g) > 1:
                f["place_group"] = known(f"place-{g[0]['id']}", "calculated", "", note)
            else:
                f["place_group"] = none("calculated", "", "no other collapse of this list nearby")
            f["earlier_here"] = known(len(earlier), "calculated", "", note) if earlier else none("calculated", "", "no surely earlier collapse of this list nearby")


def singles(left):
    """All records before joining, one per source row."""
    recs = []
    for f in (usgs, saint_elias, chugach, glacier_bay, glacier, hma, sedongpu, comcat):
        recs += f(left)
    for r in recs:
        if r["fields"]["what"]["status"] == "not_known":
            r["fields"]["what"] = known("collapse", r["fields"]["date_latest"]["source"], r["fields"]["date_latest"].get("ref", ""))
    return recs


def pairs_file(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    settings = doubles.SETTINGS
    left = []
    recs = singles(left)
    n0 = len(recs)
    nepal_2026(recs)
    decisions = {}
    for d in pairs_file(SRC / "decisions.csv"):
        decisions[tuple(sorted((d["a"], d["b"])))] = (d["decision"], d["reason"])
    recs, ask, where = join(recs, decisions, left)
    joined = sum(k != v for k, v in where.items())
    for p in sorted((DATA / "added").glob("*.csv")):
        recs += [record(r["id"], r["fields"]) for r in files.from_csv(p.read_text(encoding="utf-8"))]
    alarm_tests(recs)
    project_cases(recs, left, {l["case"]: where.get(l["record"], l["record"]) for l in pairs_file(SRC / "links.csv")})
    correct(recs)
    calculate(recs, settings)
    recs = [consistent(r) for r in recs]
    recs.sort(key=lambda r: (parse_date(val(r, "date_latest"))[1], r["id"]))
    bad = check_all(recs)
    files.write(DATA / "records.jsonl", files.dumps([r for r in recs if r["id"] not in bad]))
    for name, head, rows in (("left_out.csv", ["source", "row", "name", "reason"], sorted(left)),
                             ("ask.csv", ["closeness", "a", "b"], ask)):
        with open(DATA / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
    return dict(rows=n0, records=len(recs), refused=bad, left=Counter((l[0], l[3]) for l in left), to_judge=len(ask), joined=joined)
