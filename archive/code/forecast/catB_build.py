# Builds data/forecast/parts/cat_B.json from the record modules catB_r1.py, catB_r2.py, ...
# Each module defines RECS = [dict, ...]; missing keys are filled with the empty defaults of FIELDS.md.
import json, importlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = "./data/forecast/parts/cat_B.json"

KEYS = [
    "id", "name", "country", "lat", "lon", "failure_date", "outcome", "process_type", "volume_m3",
    "volume_note", "lithology", "cryosphere", "cryosphere_note", "sensors", "precursor_observed",
    "precursor_first_date", "precursor_duration_days", "background_velocity_mm_yr", "peak_velocity_mm_day",
    "peak_velocity_date", "velocity_points", "total_precursory_displacement_m", "trigger", "warning_issued",
    "warning_lead_time_days", "evacuation", "false_alarms_before", "fatalities", "radar_visibility",
    "insar_detected_retrospectively", "sources", "field_basis", "notes",
]
LISTS = {"sensors", "velocity_points", "sources"}
OUTCOMES = {"catastrophic_failure", "partial_failure", "no_failure_decelerated", "no_failure_still_creeping",
            "no_failure_still_accelerating", "mitigated"}


def norm(r):
    extra = set(r) - set(KEYS)
    assert not extra, (r.get("id"), extra)
    o = {}
    for k in KEYS:
        if k in r:
            o[k] = r[k]
        elif k in LISTS:
            o[k] = []
        elif k == "field_basis":
            o[k] = {}
        else:
            o[k] = ""
    assert o["outcome"] in OUTCOMES, (o["id"], o["outcome"])
    for vp in o["velocity_points"]:
        assert set(vp) == {"date", "v", "unit", "sensor", "src"}, (o["id"], vp)
    for k in o["field_basis"]:
        assert k in KEYS, (o["id"], k)
    return o


recs, seen = [], set()
i = 1
while os.path.exists(os.path.join(HERE, "catB_r%d.py" % i)):
    m = importlib.import_module("catB_r%d" % i)
    for r in m.RECS:
        o = norm(r)
        assert o["id"] not in seen, o["id"]
        seen.add(o["id"])
        recs.append(o)
    i += 1

tmp = OUT + ".part"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(recs, f, ensure_ascii=False, indent=1)
os.replace(tmp, OUT)
print(len(recs), "records ->", OUT)
for r in recs:
    print(" ", r["id"], "|", r["outcome"], "| vpts", len(r["velocity_points"]), "| FA:", (r["false_alarms_before"] or "-")[:60])
