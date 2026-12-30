"""Which dates of the holdout windows have a GSLC with a second band? Public metadata only, no product opened. Writes holdout/gslc_list.json."""
import json
from collections import Counter

from win import W, _S, net_slot, save_json

out = {}
for w in json.load(open(f"{W}/windows.json"))["windows"]:
    need = sorted({p[k] for p in w["pairs"][:12] for k in ("d1", "d2")})
    got = {}
    for sn in ("NISAR_L2_GSLC_PROVISIONAL_V1", "NISAR_L2_GSLC_V1"):
        with net_slot():
            r = _S.get("https://cmr.earthdata.nasa.gov/search/granules.umm_json",
                       params={"short_name": sn, "point": f"{w['lon']:.5f},{w['lat']:.5f}", "page_size": 500, "temporal": f"{need[0][:4]}-{need[0][4:6]}-{need[0][6:]}T00:00:00Z,"}, timeout=60)
        if r.status_code != 200:
            continue
        for g in r.json().get("items", []):
            u = g["umm"]
            n = u["GranuleUR"]
            p = n.split("_")
            d = next((q[:8] for q in p if q.startswith("202") and "T" in q), None)
            if len(p) < 9 or p[2] != "PR" or p[5] != w["track"] or p[6] != w["dirn"] or p[7] != w["frame"] or d not in need:
                continue
            h5 = next((q["URL"] for q in u.get("RelatedUrls", []) if q["URL"].startswith("https") and q["URL"].endswith(".h5")), None)
            ins = next((q["Date"] for q in u.get("ProviderDates", []) if q["Type"] == "Insert"), None)
            if h5 and (d not in got or ins < got[d]["pub"]):
                got[d] = dict(name=n, h5=h5, pub=ins)
    out[w["id"]] = got
    print(w["id"], len(got), "of", len(need), dict(Counter("_".join(v["name"].split("_")[8:11]) for v in got.values())), next(iter(got.values()))["name"] if got else "", flush=True)
save_json(f"{W}/gslc_list.json", out)
