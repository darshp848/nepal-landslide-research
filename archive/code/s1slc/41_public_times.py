"""When did the last Sentinel-1 images over Langtang become public? Catalogue records only: Copernicus Data Space (OData, no login) and NASA CMR."""
import sys

import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

H = {"User-Agent": "python-requests"}
PT = "POINT(85.5270 28.2880)"
FAIL = "2026-08-26T02:52:10Z"
for d0, d1 in (("2026-08-07", "2026-08-08"), ("2026-08-12", "2026-08-13"), ("2026-08-19", "2026-08-20"), ("2026-08-24", "2026-08-25")):
    f = (f"Collection/Name eq 'SENTINEL-1' and OData.CSC.Intersects(area=geography'SRID=4326;{PT}') and ContentDate/Start gt {d0}T00:00:00.000Z "
         f"and ContentDate/Start lt {d1}T00:00:00.000Z")
    with net_slot():
        r = requests.get("https://catalogue.dataspace.copernicus.eu/odata/v1/Products", params={"$filter": f, "$top": 50}, headers=H, timeout=60)
    print("\nCopernicus", d0, r.status_code)
    for p in sorted(r.json().get("value", []), key=lambda p: p["PublicationDate"]) if r.ok else []:
        print("  ", p["Name"][:75], "| start", p["ContentDate"]["Start"][:19], "| origin", (p.get("OriginDate") or "")[:19], "| published", p["PublicationDate"][:19],
              "| modified", (p.get("ModificationDate") or "")[:19])
    for sn in ("SENTINEL-1A_SLC", "SENTINEL-1C_SLC", "SENTINEL-1D_SLC", "SENTINEL-1_BURSTS"):
        with net_slot():
            r = requests.get("https://cmr.earthdata.nasa.gov/search/granules.umm_json", headers=H, timeout=60,
                             params={"short_name": sn, "point": "85.5270,28.2880", "temporal": f"{d0}T00:00:00Z,{d1}T00:00:00Z", "page_size": 20})
        for g in r.json().get("items", []) if r.ok else []:
            u, m = g["umm"], g["meta"]
            pd = {x["Type"]: x["Date"][:19] for x in u.get("ProviderDates", [])}
            pr = (u.get("DataGranule") or {}).get("ProductionDateTime", "")[:19]
            print("   CMR", sn, u["GranuleUR"][:80], "| produced", pr, "|", pd, "| CMR revision", m.get("revision-date", "")[:19])
print("collapse", FAIL)
