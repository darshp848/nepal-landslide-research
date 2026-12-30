"""Downloaded originals -> small tables in sources/. Needed only when a source has a new version.

    python3 -m core.extract DOWNLOAD_FOLDER        (needs openpyxl; see SOURCES.md for the files and links)

Copies only the columns we use. Free comments are not copied: some name private persons.
"""
import csv, datetime as dt, re, sqlite3, struct, sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "sources"
MONTHS = {m: i + 1 for i, m in enumerate(
    "january february march april may june july august september october november december".split())}


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows))


def s(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return repr(int(v)) if v == int(v) else repr(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def dbf(path):
    b = Path(path).read_bytes()
    n, h, l = struct.unpack("<IHH", b[4:12])
    fields, o = [], 32
    while b[o] != 13:
        fields.append((b[o:o + 11].split(b"\0")[0].decode(), b[o + 16]))
        o += 32
    for i in range(n):
        r, q, d = b[h + i * l:h + (i + 1) * l], 1, {}
        for a, w in fields:
            d[a] = r[q:q + w].decode("utf8", "replace").strip("\0 ")
            q += w
        yield d


# --- glacier failures: dates -------------------------------------------------------------------------------------
def gf_options(cell):
    """All readings of one date cell. Excel read some DD/MM as MM/DD, and stored bare years as day numbers (1905)."""
    if cell is None:
        return []
    if isinstance(cell, dt.datetime):
        d = cell.date()
        both = [d]
        if d.day <= 12 and d.day != d.month:
            both.append(dt.date(d.year, d.day, d.month))
    else:
        a, b, y = map(int, str(cell).strip().split("/"))
        both = [dt.date(y, b, a)]
    out = []
    for d in both:
        if d.year == 1905:  # a day number that is really a year
            year = (d - dt.date(1899, 12, 30)).days
            if 1899 < year < 2026:
                out.append((dt.date(year, 1, 1), dt.date(year, 12, 31)))
        else:
            out.append((d, d))
    return out


def month_span(y, m):
    return dt.date(y, m, 1), (dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(1))


SEASON = {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "fall": (9, 10, 11)}  # the source uses northern seasons everywhere


def gf_dates(d):
    """-> earliest, latest, note. Where two readings stay possible the wider range is kept."""
    day, mon, year = s(d["day"]), s(d["month"]).lower(), re.search(r"\d{4}", s(d["year"]))
    year = int(year.group()) if year else None
    cells = [d["date_min"], d["date_max"]]
    lo, hi = map(gf_options, cells)
    notes = []
    if lo or hi:
        plain = any(isinstance(c, dt.datetime) and c.day > 12 and c.year != 1905 for c in cells)
        months = (MONTHS[mon],) if mon in MONTHS else SEASON.get(mon)
        fits = []
        for i, a in enumerate(lo or [None]):
            for j, b in enumerate(hi or [None]):
                if a and b and a[0] > b[1] or plain and (i or j):
                    continue
                if months and a and b:
                    inside, x = False, a[0]
                    while x <= b[1]:
                        inside |= x.month in months
                        x += dt.timedelta(1)
                    if not inside or (year and not a[0].year <= year <= b[1].year):
                        continue
                fits.append((i + j, a, b))
        if months and len(fits) > 1:  # keep readings that start or end in the named month or season
            close = [f for f in fits if all(e is None or e[0].month in months or e[1].month in months for e in f[1:])]
            fits = close or fits
        if fits:
            a = min(f[1][0] for f in fits) if fits[0][1] else None
            b = max(f[2][1] for f in fits) if fits[0][2] else None
            if any(isinstance(c, dt.datetime) and c.year == 1905 for c in cells) or any("/1905" in s(c) for c in cells):
                notes.append("the source stores the year as a day number")
            elif len(fits) > 1:
                notes.append("day and month cannot be told apart in the source, wider range kept")
            elif fits[0][0]:
                notes.append("day and month are swapped in the source")
            if day.isdigit() and mon in MONTHS and year:
                x = dt.date(year, MONTHS[mon], int(day))
                if not a <= x <= b:
                    a, b = min(a, x), max(b, x)
                    notes.append("the single day and the range in the source disagree, both covered")
            return str(a or ""), str(b or ""), "; ".join(notes)
        notes.append("the range in the source contradicts itself, month used")
    if year and mon in MONTHS and day.isdigit():
        x = str(dt.date(year, MONTHS[mon], int(day)))
        return x, x, ""
    if year and mon in MONTHS:
        x, y = month_span(year, MONTHS[mon])
        return str(x), str(y), "; ".join(notes)
    if year:
        return f"{year}-01-01", f"{year}-12-31", f"season given as {mon}" if mon else ""
    return "", "", "no date"


HARM_BY_HAND = [  # wording the word search below would get wrong
    (r"^Cross-country ski trail was closed|^The hiking trail from the Combe|^Authorities have closed|^Ice blocks endangered the trail", ("", "")),
    (r"^Destroyed vegetation-covered residual dam|^Lake level lowered by at least|^A wave generated by the impact|^In total 24 skiers", ("", "")),
    (r"^Minor damage to the hikers", ("injuries", "")), (r"^Seven head of cattle", ("damage", "")),
    (r"^The original Bridge No.707", ("deaths", 200)), (r"^The lake outburst caused heavy economic losses", ("deaths", "")),
    (r"large swath of 400-year-old forest", ("damage", ""))]


DEATHS = [  # wording in the source -> number; read one by one on 24 December 2026
    (r"^88 deaths", 88), (r"^3 people died", 3), (r"^6 people died", 6), (r"^Two French tourists were killed", 2),
    (r"Six ski mountaineers were fatally", 6), (r"^One fatality$", 1), (r"^Death of three German", 3),
    (r"^Three individuals were killed", 3), (r"^One fatality occurred", 1), (r"^Three mountaineers died", 3),
    (r"killed 11 mountaineers", 11), (r"^3 alpinists were killed", 3), (r"^One fatality in the glacier", 1),
    (r"6 kids died", 6), (r"caused two fatalities", 2), (r"^Female hiker lost", 1), (r"One person lost his life", 1),
    (r"killed 3 tourists", 3), (r"^Death of three mountaineers", 3), (r"killed a German couple and their son", 3),
    (r'"tunnel guard" was killed', 1), (r"killed 8 mountaineers", 8), (r"^3 persons killed", 3), (r"^Man drowned", 1),
    (r"^Two tourists were killed", 2), (r"^Two people died", 2), (r"^Caused the death of a tourist", 1),
    (r"killed 9 people", 9), (r"killed 21 people at Everest", 21), (r"^16 Sherpas were killed", 16), (r"^1 person died", 1),
    (r"killed ~350 people", 350), (r"totaling 140 individuals", 140), (r"death of to 97 villagers", 97),
    (r"^Five people were killed", 5), (r"^The disaster directly killed five", 5), (r"also killed one person", 1),
    (r"^43 people dead", 43), (r"^One tourist died", 1), (r"^More than 120 people were killed", 120),
    (r"32 people were killed\. Later on 4 more", 36), (r"2 people died$", 2), (r"killed about 400 people", 400),
    (r"^4 people are dead", 4), (r"^5 fatalities", 5), (r"^Two fatalities", 2), (r"Approximately 5,000 people died", 5000),
    (r"Approximately 500 people were killed", 500), (r"^1 victim", 1), (r"^9 people killed", 9),
    (r"About 4,000 people died", 4000), (r"10 people died in Chav", 10), (r"^More than 500 fatalities", 500),
    (r"at least 1,500 lives", 1500), (r"killed two people, destroyed more than six bridges", 2)]


def gf_harm(t):
    """-> harm (deaths, injuries, damage, none, ''), deaths"""
    t = s(t)
    if not t or t in ("None", "Not mentioned in the source"):
        return "", ""
    for pat, answer in HARM_BY_HAND:
        if re.search(pat, t):
            return answer
    for pat, n in DEATHS:
        if re.search(pat, t):
            return "deaths", n
    if re.search(r"no damages? (was |were |occur)|no damage (occur|was)|Zero fatalities and zero injuries|No casualties|no damages were", t, re.I):
        return "none", 0 if re.search("fatalit|casualt", t, re.I) else ""
    if re.search(r"injur|were affected|struck and thrown", t, re.I) and not re.search("no injuries", t):
        return "injuries", ""
    if re.search(r"damag|destr|buried|killed|dead|lost|swept|washed|devastat|crushed|knocked|eroded|broken|flooding|flooded|pushed|"
                 r"covered (the|various)|displaced|inundat|disrupt|cut of|broke the stone", t, re.I):
        return "damage", 0 if re.search("Zero fatalities|no casualties|no victim|not cause any loss of life", t, re.I) else ""
    return "", ""


DOUBTS = [  # what the makers of the list say they are not sure of, in one word each
    ("whether it happened at all", r"Occurrence of the event is uncertain|argue that there was no"),
    ("what kind it was", r"process (type )?is (uncertain|not verified)|process type|not an ice avalanche|Not certain it was|not clear was it|was a landslide|"
                         r"terminal calving|which avalanche|not fully confirmed|debris flow in|trigger is unknown|supportive information"),
    ("the place", r"uncertain where|not clear on which|precise location|Precise coordinates|where exactly|same glacier\. $|same glacier|cannot confirm the presence|No glaciation"),
    ("the date", r"date are not clearly|either in spring|date is unknown|6th of June"),
    ("the volume", r"volume estimates are not")]


def glacier(dl):
    import openpyxl
    wb = openpyxl.load_workbook(dl / "gf/gf.xlsx", data_only=True)
    rows = []
    for ws in wb.worksheets[:4]:
        it = list(ws.iter_rows(values_only=True))
        head = it[0]
        for i, r in enumerate(it[1:], 2):
            d = {k: v for k, v in zip(head, r) if k}
            if not d.get("event_name"):
                continue
            a, b, note = gf_dates(d)
            harm, deaths = gf_harm(d["impact"])
            rows.append(dict(sheet=ws.title, row=i, glacier_id=s(d["glacier_id"]), event_name=s(d["event_name"]), lat=s(d["lat"]),
                             lon=s(d["lon"]), glacier_name=s(d["glacier_name"]), country=s(d["country"]), rgi_v7_id=s(d["rgi_v7_id"]),
                             date_raw="|".join(s(d[k]) for k in ("day", "month", "year", "date_min", "date_max")),
                             date_earliest=a, date_latest=b, date_note=note, hazard_type=s(d["hazard_type"]),
                             total_volume=s(d["total_volume"]), initial_volume=s(d["initial_volume"]), triggers=s(d["triggers"]),
                             harm=harm, deaths=deaths, doubt="; ".join(w for w, p in DOUBTS if re.search(p, s(d["uncertainties"])) and "RGI ID" not in s(d["uncertainties"])),
                             references=s(d["references"])))
    write("glacier_failures.csv", rows)


def hma(dl):
    import openpyxl
    rows = []
    ws = openpyxl.load_workbook(dl / "hma/p1.xlsx", data_only=True).worksheets[0]
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        if i > 2 and r[0] is not None:
            rows.append(dict(row=i, id=s(r[0]), country=s(r[2]), date=s(r[3]), lon=s(r[4]), lat=s(r[5]), location=s(r[6]),
                             type=s(r[7]), casualty=s(r[9]), volume_Mm3=s(r[10]), damage="" if s(r[12]) == "None" else s(r[12]),
                             trigger=s(r[13]), reference=s(r[17])))
    write("hma_rock_ice.csv", rows)


def alaska(dl):
    import openpyxl
    rows = []
    for d in dbf(next((dl / "se").rglob("StEliasRockAvalanches.dbf"))):
        rows.append(dict(ra=d["RA"], lat=s(float(d["Lat_hs"])), lon=s(float(d["Long_hs"])), event_date=d["EventDate"], image_year=d["ImageYear"],
                         image_date=d["ImageDate"], area_km2=s(float(d["Area"])), seismic_note="yes" if re.search("seism", d["Notes"], re.I) else "",
                         exact_date_note="yes" if re.search("exact date|actual", d["Notes"], re.I) else ""))
    write("saint_elias.csv", sorted(rows, key=lambda r: int(r["ra"])))
    rows = []
    for i, d in enumerate(dbf(next((dl / "ch").rglob("RockAvalanches.dbf")))):
        iso = lambda x: f"{x[:4]}-{x[4:6]}-{x[6:]}" if len(x) == 8 else ""
        rows.append(dict(fid=i, lat=s(float(d["Latitude"])), lon=s(float(d["Longitude"])), latest_absence=iso(d["Latest_Abs"]),
                         earliest_occurrence=iso(d["Earliest_O"]), event_date=iso(d["Date_of_Ev"]), area_km2=s(float(d["Affected_A"])),
                         presence=d["Presence_C"], id_method=d["ID_Method"], planet=d["PlanetStat"],
                         seismic_note="yes" if re.search("seism", d["Notes"], re.I) else ""))
    write("chugach.csv", rows)
    ws = openpyxl.load_workbook(dl / "gb/gb.xlsx", data_only=True).worksheets[0]
    it = list(ws.iter_rows(values_only=True))
    rows = []
    for r in it[1:]:
        d = dict(zip(it[0], r))
        g = [float(x) for x in re.findall(r"[\d.]+", d["Latitude/Longitude of Headscarp"])]
        m = re.search(r"Actual event date: ([\d/]+)", s(d["Notes"]))
        rows.append(dict(objectid=s(d["OBJECTID"]), rock_avalanche_id=s(d["Rock Avalanche Id"]), lat=round(g[0] + g[1] / 60 + g[2] / 3600, 6),
                         lon=round(-(g[3] + g[4] / 60 + g[5] / 3600), 6), event_date=s(d["Event Date Range"]), actual_date=m.group(1) if m else "",
                         area_km2=s(d["Area (sq km)"])))
    write("glacier_bay.csv", rows)


def usgs(dl):
    c = sqlite3.connect(f"file:{dl / 'db/lsseis.db'}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    csvrows = {r["Eid"]: r for r in list(csv.DictReader(open(dl / "ls/Events.csv", encoding="utf-8-sig")))[1:]}
    near = {}
    for r in c.execute("""select event_id e, count(*) n, max(detect_VHF or detect_HF or detect_IP or detect_LP) any_,
        min(case when detect_VHF or detect_HF or detect_IP or detect_LP then stasource_radius_km end) d0 from sta_nearby group by 1"""):
        near[r["e"]] = r
    rows = []
    for r in c.execute("select * from events order by Eid"):
        far = [r[k] for k in ("maxdistVHF_km", "maxdistHF_km", "maxdistIP_km", "maxdistLP_km") if r[k]]
        x = csvrows.get(str(r["Eid"]), {})
        n = near.get(r["Eid"])
        rows.append(dict(eid=r["Eid"], name=s(r["Name"]), country=s(x.get("Country")), type=s(r["Type"]), start=s(r["StartTime"])[:19],
                         lat=s(r["Latitude"]), lon=s(r["Longitude"]), loc_uncert_km=s(r["LocUncert_km"]), area_m2=s(r["Area_total"]),
                         volume=s(r["Volume"]), volume_low=s(r["Volume_low"]), volume_high=s(r["Volume_high"]),
                         other_data_quality=s(r["OtherDataQuality"]), heard_to_km=s(max(far)) if far else "",
                         nearest_heard_km=s(round(n["d0"], 1)) if n and n["d0"] is not None else ""))
    write("usgs_seismogenic.csv", rows)


def comcat(dl):
    rows = []
    for f in sorted((dl / "cc").glob("*.csv")):
        if f.stem.replace("%20", " ").lower() not in ("landslide", "rock slide", "rockslide", "debris avalanche", "avalanche"):
            continue
        for r in csv.DictReader(open(f, encoding="utf-8")):
            rows.append(dict(id=r["id"], time=r["time"][:19], lat=r["latitude"], lon=r["longitude"], mag=r["mag"], place=r["place"], type=r["type"],
                             horizontal_error_km=r["horizontalError"]))
    write("comcat.csv", sorted({r["id"]: r for r in rows}.values(), key=lambda r: r["time"]))


if __name__ == "__main__":
    dl = Path(sys.argv[1])
    for f in (glacier, hma, alaska, usgs, comcat):
        f(dl)
