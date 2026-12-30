"""List files (name, size, licence) of candidate records for published outlines. Metadata only."""
import re
import sys

import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

H = {"User-Agent": "python-requests"}


def get(url, **p):
    with net_slot():
        return requests.get(url, params=p, headers=H, timeout=25)


for r in (18306727, 6083953, 4751059, 4558692, 7408675, 24980057):
    try:
        d = get(f"https://zenodo.org/api/records/{r}").json()
        print("\nzenodo", r, d["metadata"]["title"][:100], "|", (d["metadata"].get("license") or {}).get("id"))
        for f in d["files"]:
            print("    %-60s %8.2f MB  %s" % (f["key"][:60], f["size"] / 1e6, f["links"]["self"]))
        print("   ", re.sub("<[^>]+>", " ", d["metadata"].get("description", ""))[:900])
    except Exception as e:  # noqa: BLE001
        print("zenodo", r, type(e).__name__, e)
for doi in ("10.5066/P97JTGDH", "10.5066/P14MQPGO", "10.5066/F7TT4Q4B", "10.5066/F7C827F8", "10.5066/P13FCEHC"):
    try:
        with net_slot():
            r = requests.get(f"https://doi.org/{doi}", headers=H, timeout=25)
        m = re.search(r"/item/([0-9a-f]{24})", r.url)
        print("\nusgs", doi, r.status_code, r.url)
        if m:
            d = get(f"https://www.sciencebase.gov/catalog/item/{m.group(1)}", format="json").json()
            print("   ", d.get("title", "")[:120])
            print("   ", re.sub("<[^>]+>", " ", d.get("body", ""))[:1200])
            for f in d.get("files", []):
                print("    %-60s %8.2f MB  %s" % (f["name"][:60], f.get("size", 0) / 1e6, f.get("url", "")[:140]))
            c = get("https://www.sciencebase.gov/catalog/items", parentId=m.group(1), format="json", max=20, fields="title,files").json()
            for i in c.get("items", []):
                print("   child", i["id"], i["title"][:90], [(f["name"], round(f.get("size", 0) / 1e6, 1)) for f in i.get("files", [])][:6])
    except Exception as e:  # noqa: BLE001
        print("usgs", doi, type(e).__name__, e)
for doi in ("10.5061/dryad.ghx3ffbqb",):
    try:
        d = get(f"https://datadryad.org/api/v2/datasets/doi%3A{doi.replace('/', '%2F')}")
        print("\ndryad", d.status_code, d.json().get("title", "")[:100])
    except Exception as e:  # noqa: BLE001
        print("dryad", type(e).__name__)
