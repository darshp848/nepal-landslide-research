"""Merge catalogue parts A, B, C into data/forecast/catalogue.csv (flat) and catalogue.json (full records).
No network. Run: python code/runlocal.py code/forecast/merge_catalogue.py
"""
import csv
import json
import collections

D = "./data/forecast/"
KEYS = ["id", "name", "country", "lat", "lon", "failure_date", "outcome", "process_type", "volume_m3", "volume_note",
        "lithology", "cryosphere", "cryosphere_note", "sensors", "precursor_observed", "precursor_first_date",
        "precursor_duration_days", "background_velocity_mm_yr", "peak_velocity_mm_day", "peak_velocity_date",
        "velocity_points", "total_precursory_displacement_m", "trigger", "warning_issued", "warning_lead_time_days",
        "evacuation", "false_alarms_before", "fatalities", "radar_visibility", "insar_detected_retrospectively",
        "sources", "field_basis", "notes"]

recs, seen = [], {}
for part in "ABC":
    for r in json.load(open(D + "parts/cat_%s.json" % part, encoding="utf-8")):
        r["part"] = part
        if r["id"] in seen:
            print("DUPLICATE id", r["id"], "in", part, "and", seen[r["id"]], "-> kept first")
            continue
        seen[r["id"]] = part
        extra = set(r) - set(KEYS) - {"part"}
        if extra:
            print("extra keys", r["id"], extra)
        recs.append(r)

FAILED = {"catastrophic_failure"}
for r in recs:
    r["label_failed"] = 1 if r["outcome"] in FAILED else 0

json.dump(recs, open(D + "catalogue.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
with open(D + "catalogue.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(KEYS + ["label_failed", "part"])
    for r in recs:
        row = []
        for k in KEYS + ["label_failed", "part"]:
            v = r.get(k, "")
            if isinstance(v, (list, dict)):
                v = json.dumps(v, ensure_ascii=False)
            row.append(v)
        w.writerow(row)

print(len(recs), "records")
for k in ["outcome", "precursor_observed", "warning_issued", "cryosphere", "insar_detected_retrospectively"]:
    print(k, dict(collections.Counter(r.get(k, "") for r in recs)))
num = ["volume_m3", "precursor_duration_days", "background_velocity_mm_yr", "peak_velocity_mm_day",
       "warning_lead_time_days", "total_precursory_displacement_m"]
for k in num:
    print(k, "filled:", sum(1 for r in recs if isinstance(r.get(k), (int, float))))
basis = collections.Counter()
for r in recs:
    for k, v in (r.get("field_basis") or {}).items():
        basis[str(v).split("|")[0].strip().split(" ")[0]] += 1
print("field_basis counts", dict(basis))
print()
for r in recs:
    g = lambda k: r.get(k, "") if r.get(k, "") != "" else "-"
    print("%-26s %-28s %-10s %-24s dur=%-6s v0=%-7s vpk=%-8s warn=%-8s lead=%-5s nvp=%d" % (
        r["id"][:26], r["outcome"][:28], str(g("failure_date"))[:10], str(g("precursor_observed"))[:24],
        g("precursor_duration_days"), g("background_velocity_mm_yr"), g("peak_velocity_mm_day"),
        g("warning_issued"), g("warning_lead_time_days"), len(r.get("velocity_points") or [])))
