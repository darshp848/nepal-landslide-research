"""Rebuild the catalogue from the frozen inputs in an empty folder, water routing and units included, and compare it with the delivered one.
Usage: python compare_rebuild.py [delivered folder] [scratch folder]"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

import geopandas as gpd
import pandas as pd
import pyogrio

F, X = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
K = os.environ["CAT_DATA"]
shutil.rmtree(X, ignore_errors=True)
os.makedirs(X + "data")
os.makedirs(X + "out")
for f in os.listdir(K):
    if f not in ("flow.npz", "units.npz") and not f.endswith(".log"):
        os.symlink(K + f, X + "data/" + f)
e = {**os.environ, "CAT_DATA": X + "data/"}
r = subprocess.run([sys.executable, HERE + "/build.py", X + "out/"], env=e, capture_output=True, text=True)
R = {"build_exit": r.returncode}
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
for t in ("units", "observability", "observations", "sources", "checks"):
    R[t + ".csv identical byte for byte"] = h(F + t + ".csv") == h(X + "out/" + t + ".csv")
a, b = pd.read_csv(F + "units.csv", low_memory=False), pd.read_csv(X + "out/units.csv", low_memory=False)
R["same IDs"] = list(a.unit_id) == list(b.unit_id)
R["units"] = len(b)
g, q = (gpd.read_file(p + "slope_catalogue.gpkg", layer="units") for p in (F, X + "out/"))
R["GeoPackage shapes equal"] = bool(g.geometry.geom_equals(q.geometry).all())
R["GeoPackage tables equal"] = all(pyogrio.read_dataframe(F + "slope_catalogue.gpkg", layer=t, read_geometry=False).equals(pyogrio.read_dataframe(X + "out/slope_catalogue.gpkg", layer=t, read_geometry=False)) for t in ("observations", "observability", "sources", "checks"))
R["note"] = "The GeoPackage file itself differs in bytes because it stores the time of writing."
json.dump(R, open(F + "rebuild_test.json", "w"), indent=1)
print(json.dumps(R, indent=1), r.stderr[-800:] if r.returncode else "")
