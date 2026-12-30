"""Does the validator catch mistakes? Copies a small part of the catalogue, breaks it in ten ways, one at a time, and expects each to be refused.
Usage: python test_validator.py [catalogue folder] [scratch folder]"""
import os
import shutil
import subprocess
import sys

import geopandas as gpd
import pandas as pd

import build as B

F, X = (sys.argv + ["../", "/tmp/vt/"])[1:3] if len(sys.argv) > 2 else (sys.argv[1] if len(sys.argv) > 1 else "../", "/tmp/vt/")
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda t: pd.read_csv(F + t + ".csv", keep_default_na=False, na_values=[""], low_memory=False)
u, o, b, s = rd("units"), rd("observations"), rd("observability"), rd("sources")
keep = pd.concat([u[u.status == k].head(30) for k in u.status.unique()]).unit_id
u = u[u.unit_id.isin(keep)].reset_index(drop=True)
o, b = o[o.unit_id.isin(keep)].reset_index(drop=True), b[b.unit_id.isin(keep)].reset_index(drop=True)
G = gpd.read_file(F + "slope_catalogue.gpkg", layer="units").set_index("unit_id").geometry.reindex(u.unit_id)


def run(change):
    t = {"units": u.copy(), "observations": o.copy(), "observability": b.copy(), "sources": s.copy()}
    if change:
        change(t)
    shutil.rmtree(X, ignore_errors=True)
    os.makedirs(X)
    for k, d in t.items():
        d.to_csv(X + k + ".csv", index=False)
    shutil.copy(F + "catalogue_schema.json", X)
    gpd.GeoDataFrame(t["units"], geometry=G.to_numpy()[:len(t["units"])], crs=32645).to_file(X + "slope_catalogue.gpkg", layer="units", driver="GPKG")
    for k in ("observations", "observability", "sources"):
        B.write_table(t[k], X + "slope_catalogue.gpkg", k)
    r = subprocess.run([sys.executable, HERE + "/validate.py", X], capture_output=True, text=True)
    return r.returncode, [i for i in r.stdout.splitlines() if i.startswith("PROBLEM")][:1]


def put(t, c, i, v):
    def f(d):
        d[t][c] = d[t][c].astype(object)
        d[t].loc[i, c] = v
    return f


nm = int(o.index[o.result == "no_motion_above_limit"][0])
mv = int(u.index[u.status == "moving"][0])
un = int(u.index[u.status == "not_observable"][0])
T = {"a status outside the four words": put("units", "status", 0, "stable"), "the word safe in a note": put("observations", "note", 0, "This slope is safe."), "no motion without a limit": put("observations", "detection_limit", nm, None),
     "an unseen unit called no motion": put("units", "status", un, "no_motion_above_limit"), "motion hidden by hand": put("units", "status", mv, "not_yet_examined"), "an ID that does not match its position": put("units", "easting_m", 0, u.easting_m[0] + 500),
     "a measurement for an unknown unit": put("observations", "unit_id", 0, "SU-45RUM00000000"), "an unknown source": put("observations", "source_id", 0, "someone"), "a missing pass": lambda d: d.update(observability=d["observability"].iloc[1:]), "end before start": put("observations", "end", 0, "2001-01-01")}
c, m = run(None)
ok = c == 0
print("untouched copy:", "passes" if ok else m)
for k, f in T.items():
    c, m = run(f)
    ok &= c != 0
    print(f"{k}:", "refused" if c else "NOT CAUGHT", (m or [""])[0][:110])
print("ALL AS EXPECTED" if ok else "VALIDATOR MISSED SOMETHING")
sys.exit(not ok)
