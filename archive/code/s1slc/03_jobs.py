"""List every HyP3 job on the account and rebuild jobs.json from the server, so a restart cannot cause duplicates."""
import collections
import json
import pathlib

from edl import get

D = pathlib.Path("./data/s1slc")
API = "https://hyp3-api.asf.alaska.edu"


def listing():
    jobs, url = [], f"{API}/jobs"
    while url:
        r = get(url)
        r.raise_for_status()
        d = r.json()
        jobs += d["jobs"]
        url = d.get("next")
    return jobs


if __name__ == "__main__":
    u = get(f"{API}/user").json()
    print("status", u.get("application_status"), "credits", u.get("remaining_credits"))
    js = listing()
    print(len(js), "jobs on the account:", dict(collections.Counter((j["job_type"], j["status_code"]) for j in js)))
    keep = {}
    for j in js:
        n = j.get("name") or ""
        if j["job_type"] == "INSAR_ISCE_BURST" and n[:1] == "T" and j["status_code"] != "FAILED":
            if n in keep:
                print("DUPLICATE", n)
            keep[n] = {"job_id": j["job_id"], "status": j["status_code"], "cost": j.get("credit_cost"),
                       "files": [f["url"] for f in j.get("files") or []], "expires": j.get("expiration_time")}
        elif j["status_code"] == "FAILED" or n[:1] != "T":
            print("other/failed:", j["job_type"], n, j["status_code"], j["request_time"], (j.get("logs") or [""])[0])
    tmp = D / "jobs.json.part"
    json.dump(keep, open(tmp, "w"), indent=0)
    tmp.replace(D / "jobs.json")
    print("ours:", dict(collections.Counter(v["status"] for v in keep.values())))
