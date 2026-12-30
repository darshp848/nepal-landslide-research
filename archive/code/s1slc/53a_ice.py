"""Glacier outlines (RGI 7, open Bremen mirror already used by the nisar track) for the cases its file does not cover. Zips are read in memory and not kept."""
import io
import json

import geopandas as gpd
import pandas as pd
import requests
from pathlib import Path
import sys

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

C = Path("./data/s1slc/coh")
cases = json.load(open(C / "cases.json"))
want = {"01_alaska": [k for k in cases if k.startswith(("tracy", "stelias", "pws"))], "02_western_canada_usa": ["elliot_2020"], "05_greenland_periphery": ["karrat_2017", "dickson_2023"]}
more = {"01_alaska": ["ellsworth_2022", "lamplugh_2022", "iliamna_2023", "ecstall_2022"], "02_western_canada_usa": ["ecstall_2022"], "17_southern_andes": ["villa_2017"], "12_caucasus_middle_east": ["shovi_2023"],
        "11_central_europe": ["fluchthorn_2023"]}
if sys.argv[1:] == ["more"]:  # cases of amendment 1; own files, so the first set stays as it was
    want = {f"{r}#": k for r, k in more.items()}
if sys.argv[1:] == ["more2"]:
    want = {"01_alaska##": ["peters_2023"], "06_iceland##": ["hitardalur_2018"]}
f = C / "outlines" / "rgi_more.gpkg"
parts = []
for r, ks in want.items():
    p = C / "outlines" / f"rgi_{r.replace('#', '_more')}.gpkg"
    r = r.rstrip("#")
    if not p.exists():
        with net_slot():
            q = requests.get(f"https://cluster.klima.uni-bremen.de/~fmaussion/misc/rgi7_data/l5_rgi7b1_zip/RGI2000-v7.0-G-{r}.zip", timeout=180)
        q.raise_for_status()
        z = C / "outlines" / f"_{r}.zip"
        z.write_bytes(q.content)
        g = gpd.read_file(f"zip://{z}", columns=["rgi_id"])
        z.unlink()
        keep = pd.concat([g.cx[cases[k]["centre"][0] - .9:cases[k]["centre"][0] + .9, cases[k]["centre"][1] - .4:cases[k]["centre"][1] + .4] for k in ks]).drop_duplicates("rgi_id")
        keep.to_file(p, driver="GPKG")
        print(r, len(q.content) // 10**6, "MB,", len(keep), "outlines kept", flush=True)
    parts.append(gpd.read_file(p))
if sys.argv[1:] in (["more"], ["more2"]):
    parts.append(gpd.read_file(f))
pd.concat(parts).drop_duplicates("rgi_id").to_file(f, driver="GPKG")
print("written", f.name, sum(map(len, parts)))
