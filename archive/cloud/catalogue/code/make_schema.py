"""Write catalogue_schema.json (JSON Schema 2020-12). One definition per table; enumerations are the only allowed words."""
import json
import sys

NAME = {"$comment": "names shared with event_schema.json: quantity, direction, start, end, detection_limit, sensor kinds, platform, track, record_status"}
s, n, i = {"type": "string"}, {"type": ["number", "null"]}, {"type": "integer"}
date = {"type": "string", "pattern": r"^(\d{4}-\d{2}-\d{2})?$"}
uid = {"type": "string", "pattern": r"^SU-45R[T-V][LMK]\d{8}$", "description": "SU- plus the 10 m MGRS square of the pixel deepest inside the unit"}
frac = {"type": "number", "minimum": 0, "maximum": 1}
state = {"type": "string", "enum": ["well", "poorly", "not_at_all", "outside_swath"]}
nn = lambda lo=None, hi=None: {"type": ["number", "null"], **({"minimum": lo} if lo is not None else {}), **({"maximum": hi} if hi is not None else {})}
d = lambda x, t: {**x, "description": t}

units = {
    "unit_id": uid,
    "lon": {"type": "number", "minimum": 84, "maximum": 87}, "lat": {"type": "number", "minimum": 27, "maximum": 29}, "easting_m": {"type": "number"}, "northing_m": {"type": "number"},
    "area_km2": d({"type": "number", "exclusiveMinimum": 0}, "map area"), "surface_area_km2": d({"type": "number", "exclusiveMinimum": 0}, "along the slope"), "steep_high_km2": d({"type": "number", "minimum": 0}, "over 30 degrees above 4000 m"),
    "elev_min_m": {"type": "number"}, "elev_mean_m": {"type": "number"}, "elev_max_m": {"type": "number"}, "slope_mean_deg": {"type": "number", "minimum": 0, "maximum": 90}, "aspect_deg": {"type": "number", "minimum": 0, "maximum": 360},
    "aspect_class": {"type": "string", "enum": ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]}, "aspect_agreement": d(frac, "1 = the whole unit faces one way"),
    "surface_class": d({"type": "string", "enum": ["rock", "ice", "debris", "uncertain"]}, "from RGI 7.0, WorldCover 2021 and slope; ice = snow or clean ice, debris = bare ground on a mapped glacier, rock = bare and at least 40 degrees off glacier"),
    "glacier_share": frac, "snow_ice_share": frac, "bare_share": frac, "vegetated_share": frac,
    **{f"seen_{p}": state for p in ("s1_85A", "s1_12A", "s1_158A", "s1_19D", "s1_121D", "nisar_98A", "nisar_26A", "nisar_170A", "nisar_48D", "nisar_149D")},
    "n_passes_well_s1": i, "n_passes_well_nisar": i, "best_pass": s, "best_pass_share_well": frac, "any_pass_share_well": d(frac, "share of the unit well seen by at least one pass"),
    "in_insar_window": {"type": "boolean"}, "insar_measurable_share": frac, "smallest_motion_cm_per_yr": d(nn(0), "steady downslope motion that interferometry could show here"), "smallest_motion_basis": {"type": "string", "enum": ["tested in this window", "expected, not tested", "none stated"]},
    "smallest_motion_nisar_m_per_pair": nn(0), "last_seen": d(date, "last acquisition over the unit by a pass that sees it well, else poorly"), "last_seen_pass": s,
    "delay_until_public_days_median": nn(0), "delay_until_public_days_max": nn(0), "n_observations": i, "n_motion_observations": i,
    "status": {"type": "string", "enum": ["moving", "no_motion_above_limit", "not_observable", "not_yet_examined"]}, "status_reason": {"type": "string", "minLength": 5}, "status_limit": d(s, "required for moving and no_motion_above_limit"), "status_period_start": date, "status_period_end": date, "sources_disagree": {"type": "boolean"},
    **{f"exploratory_unseen_weight_{a}_{b}": d(frac, t) for a, t in (("slow", "EXPLORATORY. Share of the chance of missing steady motion of 5 cm/yr that is left after the looks so far; 1 = never looked. Not a probability of collapse."), ("fast", "EXPLORATORY. The same for motion of 0.5 m or more per 12 days in summer 2026. Not a probability of collapse.")) for b in ("low", "high")},
    "path_settlement_km": d(nn(0), "along the flow line to the first mapped settlement"), "path_settlement_drop_m": nn(), "path_settlement_name": s, "path_settlement_buildings_150m": i, "nearest_settlement_straight_km": nn(0),
    "travel_min_fast": d(nn(0), "minutes at 48 m/s"), "travel_min_middle": d(nn(0), "minutes at 20 m/s"), "travel_min_slow": d(nn(0), "minutes at 10 m/s"),
    **{f"path_{a}_km": nn(0) for a in ("river", "road", "bridge", "hydropower", "lake")},
    "people_within_10km_downstream": {"type": "string", "enum": ["yes", "none_mapped"]}, "gorkha2015_landslide_sources": d(i, "-1 = the unit could not be mapped then"), "gorkha2015_mapped_share": frac,
    "check_done": s, "check_result": s, "checked_by": s, "record_status": {"type": "string", "enum": ["draft", "checked_by_second_reader", "confirmed_by_data_owner"]}, "status_as_of": date, "catalogue_version": s, "provenance": {"type": "string", "minLength": 3}, "licence": {"type": "string", "minLength": 3}}
observability = {
    "unit_id": uid, "platform": s, "track": {"type": "string", "pattern": r"^\d+[AD]$"}, "look": {"type": "string", "enum": ["east", "west"]}, "state": state, "share_well": frac, "share_poor": frac, "share_shadow": frac, "share_layover": frac, "share_outside": frac,
    "mean_abs_sensitivity": d(nn(0, 1), "share of downslope motion that points along the line of sight"), "last_seen": date, "last_seen_public_before_event": d(date, "last acquisition already in the public archive on 25 Aug 2026"),
    "delay_days_median": nn(0), "delay_days_max": nn(0), "n_acquisitions_since_20jul": i, "smallest_motion": nn(0), "smallest_motion_unit": s, "smallest_motion_basis": s}
observations = {
    "obs_id": {"type": "string", "pattern": r"^OB-\d{6}$"}, "unit_id": {"type": "string", "pattern": r"^(SU-45R[T-V][LMK]\d{8})?$", "description": "empty when the measurement lies outside every unit"}, "source_id": s, "source_ref": s,
    "quantity": {"type": "string", "enum": ["velocity", "displacement", "cumulative_displacement", "crack_opening", "seismic_event_rate", "coherence", "strain_rate"]}, "value": n, "value_unit": s, "sign_convention": s,
    "direction": {"type": "string", "enum": ["line_of_sight", "slope_parallel", "horizontal", "vertical", "3d", "unknown"]}, "start": {**date, "minLength": 10}, "end": {**date, "minLength": 10},
    "uncertainty_kind": {"type": "string", "enum": ["std", "range", "ci68", "ci95", "factor", "digitising", "not_stated"]}, "uncertainty_low": n, "uncertainty_high": n, "detection_limit": nn(0),
    "result": {"type": "string", "enum": ["motion", "motion_below_rule", "motion_unresolved", "motion_disputed", "motion_failed_direction_check", "reversed_sign_check", "no_motion_above_limit", "not_measurable", "no_detection_coverage_unknown"]},
    "sensor_kind": {"type": "string", "enum": ["sar_insar", "sar_offset_tracking", "sar_amplitude", "optical_offset_tracking", "optical_visual", "gb_insar", "gb_radar_doppler", "gnss", "total_station", "extensometer", "crackmeter", "seismic", "lidar_dem_differencing", "photogrammetry", "eyewitness"]},
    "platform": s, "track": s, "method": {"type": "string", "minLength": 3}, "spatial_support": s, "processing_version": s, "data_public_on": date, "result_public_on": d(date, "empty = not published"), "licence": {"type": "string", "minLength": 3}, "recorded_on": {**date, "minLength": 10}, "recorded_by": s, "note": s}
sources = {"source_id": s, "title": s, "doi_or_url": s, "licence": {"type": "string", "minLength": 3}, "version": s, "data_public_on": date, "result_public_on": date, "note": s}
checks = {"unit_id": uid, "check_type": s, "result": {"type": "string", "enum": ["glacier", "debris", "rock_slope", "nothing_clear"]}, "checked_by": s, "checked_on": {**date, "minLength": 10}, "images": s, "note": s}

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "https://example.org/slope-units/v0.1/schema.json", "title": "Catalogue of high slopes: what is known and what cannot be seen (prototype v0.1)",
    "description": "Research prototype. Not a hazard map and not a warning. Status words are limited to four; the words stable and safe are not allowed anywhere. Terms follow event_schema.json where they fit.", **NAME,
    "$defs": {k: {"type": "object", "additionalProperties": False, "required": list(v), "properties": v} for k, v in dict(units=units, observability=observability, observations=observations, sources=sources, checks=checks).items()}}
schema["$defs"]["units"]["allOf"] = [
    {"if": {"properties": {"status": {"enum": ["moving", "no_motion_above_limit"]}}}, "then": {"properties": {"status_limit": {"minLength": 1}, "status_period_start": {"minLength": 10}, "status_period_end": {"minLength": 10}, "n_observations": {"minimum": 1}}}},
    {"if": {"properties": {"status": {"const": "moving"}}}, "then": {"properties": {"n_motion_observations": {"minimum": 1}}}},
    {"if": {"properties": {"status": {"const": "not_observable"}}}, "then": {"properties": {"n_passes_well_s1": {"const": 0}, "n_passes_well_nisar": {"const": 0}, "n_motion_observations": {"const": 0}}}}]
schema["$defs"]["observations"]["allOf"] = [
    {"if": {"properties": {"result": {"const": "no_motion_above_limit"}}}, "then": {"properties": {"detection_limit": {"type": "number"}}}},
    {"if": {"properties": {"result": {"const": "motion"}}}, "then": {"properties": {"value": {"type": "number"}, "value_unit": {"minLength": 1}, "sign_convention": {"minLength": 3}}}}]
json.dump(schema, open((sys.argv[1] if len(sys.argv) > 1 else "../") + "catalogue_schema.json", "w"), indent=1)
print({k: len(v["properties"]) for k, v in schema["$defs"].items()})
