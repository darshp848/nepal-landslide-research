"""Merge parts/_catC_b*.json fragments (records with only non-empty keys) into parts/cat_C.json with the full
FIELDS.md key set. Local only, no network. usage: python catC_merge.py"""
import json, glob, os

D = "./data/forecast/parts/"
KEYS = ["id", "name", "country", "lat", "lon", "failure_date", "outcome", "process_type", "volume_m3", "volume_note",
        "lithology", "cryosphere", "cryosphere_note", "sensors", "precursor_observed", "precursor_first_date",
        "precursor_duration_days", "background_velocity_mm_yr", "peak_velocity_mm_day", "peak_velocity_date",
        "velocity_points", "total_precursory_displacement_m", "trigger", "warning_issued", "warning_lead_time_days",
        "evacuation", "false_alarms_before", "fatalities", "radar_visibility", "insar_detected_retrospectively",
        "sources", "field_basis", "notes"]
LISTS = {"sensors", "velocity_points", "sources"}
OUTC = {"catastrophic_failure", "partial_failure", "no_failure_decelerated", "no_failure_still_creeping",
        "no_failure_still_accelerating", "mitigated"}
PREC = {"yes_before_event", "yes_retrospective_only", "looked_none_found", "not_examined", "unknown"}

out, seen = [], set()
for f in sorted(glob.glob(D + "_catC_b*.json")):
    for r in json.load(open(f, encoding="utf-8")):
        bad = [k for k in r if k not in KEYS]
        assert not bad, (r.get("id"), bad)
        assert r["id"] not in seen, r["id"]
        seen.add(r["id"])
        assert r["outcome"] in OUTC, r["id"]
        assert r["precursor_observed"] in PREC, r["id"]
        full = {}
        for k in KEYS:
            if k in r:
                full[k] = r[k]
            elif k in LISTS:
                full[k] = []
            elif k == "field_basis":
                full[k] = {}
            else:
                full[k] = ""
        # "*" in field_basis = default basis for every filled key not listed explicitly
        if "*" in full["field_basis"]:
            fb = dict(full["field_basis"])
            dflt = fb.pop("*")
            for k in KEYS:
                if k not in ("id", "name", "field_basis", "sources", "notes") and full[k] not in ("", []) and k not in fb:
                    fb[k] = dflt
            full["field_basis"] = fb
        # every filled key should have a basis
        miss = [k for k in KEYS if k not in ("id", "name", "field_basis", "sources", "notes", "country")
                and full[k] not in ("", []) and k not in full["field_basis"] and "*" not in full["field_basis"]]
        if miss:
            print("no basis:", r["id"], miss)
        out.append(full)
tmp = D + "cat_C.json.part"
json.dump(out, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
os.replace(tmp, D + "cat_C.json")
print(len(out), "records ->", D + "cat_C.json")
