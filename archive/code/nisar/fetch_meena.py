"""Zenodo 22730419 (Meena 2026, CC BY 4.0): download once under net_slot, check the published md5, list, unpack small data files only."""
import hashlib
import os
import sys
import zipfile

import requests

ROOT = "."
sys.path.insert(0, f"{ROOT}/code")
from netcap import net_slot  # noqa: E402

D = f"{ROOT}/data/nisar/ext_meena_zenodo_22730419"
Z = f"{D}/data.zip"
os.makedirs(D, exist_ok=True)
if not os.path.exists(Z):
    h = hashlib.md5()
    with net_slot(), requests.get("https://zenodo.org/api/records/22730419/files/bhotekoshi2026_nisar_data-and-code_CC-BY-4.0.zip/content", stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(Z + ".part", "wb") as f:
            for b in r.iter_content(1 << 20):
                f.write(b)
                h.update(b)
    if h.hexdigest() != "b07b7eb3b3178d3f69d5bca009cb0db4":
        os.remove(Z + ".part")
        raise SystemExit("md5 mismatch, file removed")
    os.replace(Z + ".part", Z)
    print("md5 ok")
KEEP = (".csv", ".geojson", ".json", ".gpkg", ".md", ".txt", ".shp", ".shx", ".dbf", ".prj")
with zipfile.ZipFile(Z) as z:
    for i in z.infolist():
        k = i.filename.lower().endswith(KEEP) and i.file_size < 30e6 and ".." not in i.filename and not i.filename.startswith(("/", "\\"))
        print(f"{i.file_size:>11d} {'unpacked' if k else 'left':8s} {i.filename}")
        if k:
            z.extract(i, f"{D}/files")
