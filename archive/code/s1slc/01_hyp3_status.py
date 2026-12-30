"""Read-only check: is this account already approved to submit HyP3 jobs? Also list bursts over the source."""
import json

import requests
from edl import get

r = get("https://hyp3-api.asf.alaska.edu/user")
print("hyp3 /user", r.status_code)
try:
    d = r.json()
    print({k: d.get(k) for k in ("application_status", "remaining_credits", "credits_per_month", "detail")})
except ValueError:
    print(r.text[:200])

q = {"dataset": "SLC-BURST", "intersectsWith": "POINT(85.5251 28.2884)", "output": "geojson",
     "polarization": "VV", "maxResults": 2000}
out = []
for a, b in [("2026-05-25T00:00:00Z", "2026-08-26T00:00:00Z"), ("2018-05-25T00:00:00Z", "2018-09-10T00:00:00Z"),
             ("2024-05-25T00:00:00Z", "2024-09-10T00:00:00Z"), ("2025-05-25T00:00:00Z", "2025-09-10T00:00:00Z")]:
    r = requests.get("https://api.daac.asf.alaska.edu/services/search/param", params={**q, "start": a, "end": b}, timeout=120)
    fs = r.json()["features"]
    out += fs
    print(a[:4], len(fs))
json.dump(out, open("./data/s1slc/bursts.json", "w"))
for f in out:
    p = f["properties"]
    b = p.get("burst", {})
    print(p["startTime"][:16], p["platform"], p["pathNumber"], b.get("fullBurstID"), b.get("subswath"), p["polarization"], p.get("bytes"))
print(json.dumps(out[0]["properties"], indent=0)[:2500])
