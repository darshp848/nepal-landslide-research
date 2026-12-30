"""Check a catalogue folder. Usage: python validate.py [folder]. Exit code 0 only if everything passes.
Every row is checked against catalogue_schema.json, then links between tables, the status rule, the forbidden words, and that GeoPackage and CSV agree."""
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from jsonschema import Draft202012Validator

F = sys.argv[1] if len(sys.argv) > 1 else "../"
S = json.load(open(os.path.join(F, "catalogue_schema.json")))
bad = []


def fail(msg):
    bad.append(msg)


def rows(df, props):
    """Typed records: empty text stays '', empty numbers become None."""
    out = {}
    for c in df.columns:
        t = props.get(c, {}).get("type")
        t = [t] if isinstance(t, str) else (t or [])
        if "string" in t:
            out[c] = df[c].fillna("").astype(str).tolist()
        elif t == ["integer"]:
            out[c] = [int(v) if float(v).is_integer() else float(v) for v in df[c]]
        elif t == ["boolean"]:
            out[c] = [bool(v) if str(v) in ("True", "False", "0", "1") else str(v) for v in df[c].map(lambda v: {"True": True, "False": False}.get(str(v), v))]
        else:
            out[c] = [None if pd.isna(v) else float(v) for v in df[c]]
    k = list(out)
    return [dict(zip(k, r)) for r in zip(*out.values())]


T = {}
for t in ("units", "observability", "observations", "sources", "checks"):
    p = os.path.join(F, t + ".csv")
    if not os.path.exists(p):
        if t != "checks":
            fail(f"{t}.csv is missing")
        continue
    T[t] = pd.read_csv(p, low_memory=False, keep_default_na=False, na_values=[""])
    D = S["$defs"][t]
    if list(T[t].columns) != list(D["properties"]) and set(T[t].columns) != set(D["properties"]):
        fail(f"{t}: columns differ from the schema: {sorted(set(T[t].columns) ^ set(D['properties']))}")
    v = Draft202012Validator(D)
    n = 0
    for i, r in enumerate(rows(T[t], D["properties"])):
        if not v.is_valid(r):
            e = next(v.iter_errors(r))
            n += 1
            if n <= 5:
                fail(f"{t} row {i + 2}: {'/'.join(map(str, e.path))} {e.message[:160]}")
    if n > 5:
        fail(f"{t}: {n} rows fail in all")
    print(f"{t}: {len(T[t])} rows checked, {n} fail")

u, o, b, s = (T[k] for k in ("units", "observations", "observability", "sources"))
if u.unit_id.duplicated().any():
    fail("unit_id is not unique")
if o.obs_id.duplicated().any():
    fail("obs_id is not unique")
ids = set(u.unit_id)
for t in ("observations", "observability", "checks"):
    if t in T:
        x = set(T[t].unit_id.dropna()) - ids
        if x:
            fail(f"{t}: {len(x)} unit_id not in units")
x = set(o.source_id) - set(s.source_id)
if x:
    fail(f"observations: unknown source {x}")
if b.duplicated(["unit_id", "platform", "track"]).any() or len(b) != len(u) * b.groupby(["platform", "track"]).ngroups:
    fail("observability: not exactly one row per unit and pass")

# the ID must be the 10 m MGRS square of the unit's own anchor
e, n = u.easting_m.astype(int), u.northing_m.astype(int)
want = ["SU-45R" + "STUVWXYZ"[a // 100000 - 1] + "ABCDEFGHJKLMNPQRSTUV"[(c // 100000) % 20] + f"{a % 100000 // 10:04d}{c % 100000 // 10:04d}" for a, c in zip(e, n)]
if (u.unit_id != want).any():
    fail("some IDs do not match their position")

# status must follow from the observations and the visibility, by the written rule
r = o.dropna(subset=["unit_id"])
mv, nm = set(r[r.result == "motion"].unit_id), set(r[r.result == "no_motion_above_limit"].unit_id)
w = u.n_passes_well_s1 + u.n_passes_well_nisar
want = np.where(u.unit_id.isin(mv), "moving", np.where(u.unit_id.isin(nm), "no_motion_above_limit", np.where(w == 0, "not_observable", "not_yet_examined")))
if (u.status != want).any():
    fail(f"status differs from the rule in {(u.status != want).sum()} units")
c = (b.state == "well").groupby(b.unit_id).sum().reindex(u.unit_id).to_numpy()
if (c != w.to_numpy()).any():
    fail("number of passes that see a unit well disagrees between tables")
if (pd.to_datetime(o.end) < pd.to_datetime(o.start)).any():
    fail("an observation ends before it starts")
q = u.dropna(subset=["travel_min_fast"])
if not ((q.travel_min_fast <= q.travel_min_middle) & (q.travel_min_middle <= q.travel_min_slow)).all():
    fail("travel times out of order")
if not (u.exploratory_unseen_weight_slow_low <= u.exploratory_unseen_weight_slow_high + 1e-9).all() or not (u.exploratory_unseen_weight_fast_low <= u.exploratory_unseen_weight_fast_high + 1e-9).all():
    fail("exploratory weights out of order")

# words that must never describe a unit
W = re.compile(r"\b(?:stable|unstable|safe|unsafe|about to fail|imminent)\b", re.I)
for t in ("units", "observability", "observations", "checks"):
    if t in T:
        for k in T[t].select_dtypes(include=["object", "string"]).columns:
            h = T[t][k].dropna().astype(str)
            h = h[h.str.contains(W)]
            if len(h):
                fail(f"{t}.{k}: forbidden word in {len(h)} rows, e.g. {h.iloc[0][:80]!r}")

g = os.path.join(F, "slope_catalogue.gpkg")
if os.path.exists(g):
    import geopandas as gpd
    import pyogrio
    G = gpd.read_file(g, layer="units")
    if list(G.unit_id) != list(u.unit_id) or (G.status != u.status).any():
        fail("GeoPackage and CSV units differ")
    if not G.geometry.is_valid.all():
        fail(f"{(~G.geometry.is_valid).sum()} invalid shapes")
    if (abs(G.geometry.area / 1e6 - u.area_km2) > 1e-3).any():
        fail("areas differ from the shapes")
    for t in ("observations", "observability", "sources"):
        k = pyogrio.read_info(g, layer=t)["features"]
        if k != len(T[t]):
            fail(f"GeoPackage layer {t} has {k} rows, CSV {len(T[t])}")
else:
    fail("slope_catalogue.gpkg is missing")

print("\n".join(["PROBLEM: " + m for m in bad]) or "ALL CHECKS PASS")
sys.exit(bool(bad))
