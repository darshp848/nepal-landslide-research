"""Add one satellite pass, and any measurements made from it, as a new version of the catalogue.
Usage: python add_pass.py <old folder> <pass.json> <measurements.csv or -> <new folder>
The old folder is never changed. Old observations are copied as they are; new ones are added below them with new numbers.
Only then is the status worked out again, by the same written rule. The new folder is checked with validate.py at the end.

A pass on a track the catalogue already has needs only its date, publication time and footprint. A new track or a new satellite also needs
its own visibility: add its band to visibility_class.tif and downslope_sensitivity_x100.tif, its name to PASSES in build.py, and rebuild."""
import json
import os
import shutil
import subprocess
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

import build as B

old, pj, mc, new = sys.argv[1:5]
os.makedirs(new, exist_ok=True)
p = json.load(open(pj))
rd = lambda t: pd.read_csv(os.path.join(old, t + ".csv"), keep_default_na=False, na_values=[""], low_memory=False)
u, o, b = rd("units"), rd("observations"), rd("observability")
u0 = u.copy()
track_mask = (b.platform == p["platform"]) & (b.track == p["track"])
if not track_mask.any():
    sys.exit("This track is not in the catalogue yet: see the note at the top of add_pass.py.")
seen = u.set_index("unit_id").index.to_series()
inside = pd.Series(shapely.contains(shapely.Polygon(p["footprint_lon_lat"]), shapely.points(u.lon, u.lat)), index=u.unit_id)
delay = (pd.Timestamp(p["public"]) - pd.Timestamp(p["acquired"])).total_seconds() / 86400
row = track_mask & b.unit_id.map(inside) & b.state.isin(["well", "poorly"])
b.loc[row, "last_seen"] = np.maximum(b.loc[row, "last_seen"].fillna("").astype(str), p["acquired"][:10])
b.loc[track_mask, "n_acquisitions_since_20jul"] += 1
b.loc[track_mask, "delay_days_max"] = np.maximum(b.loc[track_mask, "delay_days_max"], round(delay, 1))
if mc != "-":
    m = pd.read_csv(mc, keep_default_na=False, na_values=[""])
    miss = set(m.unit_id) - set(u.unit_id)
    if miss:
        sys.exit(f"Unknown units: {miss}")
    m["obs_id"] = [f"OB-{len(o) + i + 1:06d}" for i in range(len(m))]
    m["data_public_on"], m["recorded_on"] = p["public"][:10], p["public"][:10]
    o2 = pd.concat([o, m.reindex(columns=o.columns)], ignore_index=True)
else:
    o2 = o.copy()
assert o2.iloc[:len(o)].astype(str).equals(o.astype(str)), "an old observation changed"
f = o2.copy()
for c in ("unit_id", "platform", "data_public_on", "result_public_on"):
    f[c] = f[c].fillna("")
S = B.status(u.unit_id, f, (u.n_passes_well_s1 + u.n_passes_well_nisar).to_numpy(), u.best_pass_share_well.to_numpy())
for c in S:
    u[c] = S[c].to_numpy()
g = f[f.unit_id != ""]
u["n_observations"] = u.unit_id.map(g.groupby("unit_id").size()).fillna(0).astype(int)
u["n_motion_observations"] = u.unit_id.map(g[g.result == "motion"].groupby("unit_id").size()).fillna(0).astype(int)
rank = b.state.map({"well": 1, "poorly": 0})
l = b[rank.notna()].assign(k=rank).sort_values(["k", "last_seen"], kind="stable").groupby("unit_id").tail(1).set_index("unit_id").reindex(u.unit_id)
u["last_seen"] = l.last_seen.to_numpy()
u["last_seen_pass"] = (l.platform + " " + l.track).to_numpy()
u["delay_until_public_days_median"], u["delay_until_public_days_max"] = l.delay_days_median.to_numpy(), l.delay_days_max.to_numpy()
u["status_as_of"], u["catalogue_version"] = p["public"][:10], p["new_version"]
for t, d in (("units", u), ("observations", o2), ("observability", b)):
    d.to_csv(os.path.join(new, t + ".csv"), index=False)
for t in ("sources.csv", "checks.csv", "catalogue_schema.json"):
    if os.path.exists(os.path.join(old, t)):
        shutil.copy(os.path.join(old, t), new)
G = gpd.read_file(os.path.join(old, "slope_catalogue.gpkg"), layer="units")
q = os.path.join(new, "slope_catalogue.gpkg")
if os.path.exists(q):
    os.remove(q)
gpd.GeoDataFrame(u, geometry=G.set_index("unit_id").geometry.reindex(u.unit_id).to_numpy(), crs=G.crs).to_file(q, layer="units", driver="GPKG")
for t, d in (("observations", o2), ("observability", b), ("sources", rd("sources"))):
    B.write_table(d, q, t)
ch = []
for c in ("status", "status_reason", "sources_disagree", "last_seen", "n_observations"):
    x, y = u0[c].fillna("").astype(str), u[c].fillna("").astype(str)
    for i in np.nonzero((x != y).to_numpy())[0]:
        ch.append((u.unit_id[i], c, x[i], y[i]))
ch = pd.DataFrame(ch, columns=["unit_id", "field", "before", "after"])
ch.to_csv(os.path.join(new, "changes.csv"), index=False)
print(ch.field.value_counts().to_dict())
print(ch[ch.unit_id.isin(set(o2.unit_id.iloc[len(o):])) & (ch.field != "last_seen")].to_string())
sys.exit(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate.py"), new]).returncode)
