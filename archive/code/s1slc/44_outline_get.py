"""Fetch the small open files that hold published scar outlines, elevation-change grids or exact event times. Small files only (< 6 MB each)."""
import io
import pathlib
import re
import sys
import zipfile

import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

O = pathlib.Path("./data/s1slc/coh/outlines")
H = {"User-Agent": "python-requests"}
MAX = 6e6


def get(url, **k):
    with net_slot():
        return requests.get(url, headers=H, timeout=40, **k)


def sb(item, keep):
    d = get(f"https://www.sciencebase.gov/catalog/item/{item}", params={"format": "json"}).json()
    for f in d.get("files", []):
        if re.search(keep, f["name"]) and f.get("size", 0) < MAX:
            yield f["name"], f["url"]


jobs = []
for name, item, keep in (("usgs_pws", "66a26931d34ec831f2c2ce0c", r"RockAval|HeadscarpToe|Attributes"), ("usgs_stelias", "5ec349de82ce476925e8a155", r"RockAvalanches|RockAvHS|LandsatIm"),
                         ("usgs_glacierbay", "57c9ad65e4b0f2f0cec1923b", r"xlsx$")):
    try:
        jobs += [(name, a, b) for a, b in sb(item, keep)]
    except Exception as e:  # noqa: BLE001
        print(name, type(e).__name__, e)
Z = "https://zenodo.org/api/records/"
jobs += [("elliot_2020", n, f"{Z}6083953/files/{n}/content") for n in ("Elliot_dh_3m.asc", "Elliot_dh_3m.prj", "README__Geertsema_et_al_GRL_Elliot_hazard_cascade.txt")]
jobs += [("baige_2018", n, f"{Z}7408675/files/{requests.utils.quote(n)}/content") for n in ("lanslide source materials.txt",)]
for case, name, url in jobs:
    d = O / case
    d.mkdir(parents=True, exist_ok=True)
    p = d / name.replace(" ", "_")
    try:
        if not p.exists():
            r = get(url)
            r.raise_for_status()
            if len(r.content) > MAX:
                print("too large", name)
                continue
            p.write_bytes(r.content)
        print(case, p.name, p.stat().st_size)
        if p.suffix == ".zip":
            print("   ", [i.filename for i in zipfile.ZipFile(io.BytesIO(p.read_bytes())).infolist()][:12])
        elif p.suffix in (".txt", ".asc", ".csv", ".prj"):
            print("\n".join("    " + t[:300] for t in p.read_text(encoding="utf8", errors="replace").splitlines()[:8]))
    except Exception as e:  # noqa: BLE001
        print(case, name, type(e).__name__, str(e)[:150])
for u in ("https://ds.iris.edu/spudservice/esec/ids?format=json", "https://ds.iris.edu/spud/esec", "https://ds.iris.edu/ds/products/esec/"):
    try:
        r = get(u)
        (O / "esec").mkdir(exist_ok=True)
        (O / "esec" / re.sub(r"\W+", "_", u.split("//")[1])).write_bytes(r.content[:3_000_000])
        print(u, r.status_code, len(r.content), re.sub(r"\s+", " ", r.text[:300]))
    except Exception as e:  # noqa: BLE001
        print(u, type(e).__name__)
