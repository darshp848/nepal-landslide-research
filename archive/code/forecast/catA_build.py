# Builds data/forecast/parts/cat_A.json from the record modules catA_recs*.py (plain python dicts).
# Run:  python catA_build.py     (no network, no heavy CPU)
import json, os, sys, glob, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "./data/forecast/parts/cat_A.json"

KEYS = ["id", "name", "country", "lat", "lon", "failure_date", "outcome", "process_type", "volume_m3",
        "volume_note", "lithology", "cryosphere", "cryosphere_note", "sensors", "precursor_observed",
        "precursor_first_date", "precursor_duration_days", "background_velocity_mm_yr", "peak_velocity_mm_day",
        "peak_velocity_date", "velocity_points", "total_precursory_displacement_m", "trigger", "warning_issued",
        "warning_lead_time_days", "evacuation", "false_alarms_before", "fatalities", "radar_visibility",
        "insar_detected_retrospectively", "sources", "field_basis", "notes"]
LISTS = {"sensors", "velocity_points", "sources"}
OUTCOMES = {"catastrophic_failure", "partial_failure", "no_failure_decelerated", "no_failure_still_creeping",
            "no_failure_still_accelerating", "mitigated"}
CRYO = {"permafrost", "glacier_ice", "both", "none", "unknown"}
PREC = {"yes_before_event", "yes_retrospective_only", "looked_none_found", "not_examined", "unknown"}
WARN = {"yes", "no", "partial", "not_applicable"}


def norm(r):
    r = dict(r)
    default = r.pop("_basis", "")   # default basis for every non-empty key not listed in field_basis
    out = {}
    for k in KEYS:
        if k in r:
            out[k] = r[k]
        elif k in LISTS:
            out[k] = []
        elif k == "field_basis":
            out[k] = {}
        else:
            out[k] = ""
    extra = set(r) - set(KEYS)
    assert not extra, (r.get("id"), extra)
    fb = dict(out["field_basis"])
    if default:
        for k in KEYS:
            if k in ("id", "sources", "field_basis", "notes"):
                continue
            if out[k] not in ("", [], {}) and k not in fb:
                fb[k] = default
    out["field_basis"] = {k: fb[k] for k in KEYS if k in fb}
    assert out["outcome"] in OUTCOMES, (out["id"], out["outcome"])
    assert out["cryosphere"] in CRYO | {""}, (out["id"], out["cryosphere"])
    assert out["precursor_observed"] in PREC | {""}, (out["id"], out["precursor_observed"])
    assert out["warning_issued"] in WARN | {""}, (out["id"], out["warning_issued"])
    for vp in out["velocity_points"]:
        assert set(vp) == {"date", "v", "unit", "sensor", "src"}, (out["id"], vp)
    for s in out["sources"]:
        assert set(s) == {"doi", "url", "cite"}, (out["id"], s)
    return out


def main():
    recs = []
    for f in sorted(glob.glob(os.path.join(HERE, "catA_recs*.py"))):
        spec = importlib.util.spec_from_file_location(os.path.basename(f)[:-3], f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        recs.extend(m.RECS)
    ids = [r["id"] for r in recs]
    assert len(ids) == len(set(ids)), "duplicate ids"
    out = [norm(r) for r in recs]
    tmp = OUT + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, OUT)
    print(len(out), "records ->", OUT)
    for r in out:
        print(" ", r["id"], "| vpts", len(r["velocity_points"]), "| src", len(r["sources"]))


if __name__ == "__main__":
    main()
