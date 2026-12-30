"""Submit HyP3 burst InSAR pairs. Usage: 02_submit.py [validate|submit] group...
Pairs already submitted (recorded in jobs.json) are skipped, so re-running is safe."""
import datetime as dt
import json
import pathlib
import sys

from edl import get

D = pathlib.Path("./data/s1slc")
API = "https://hyp3-api.asf.alaska.edu"
BID = {19: "019_039570_IW1", 121: "121_258660_IW3", 85: "085_180590_IW2"}


def scenes():
    out = {}
    for f in json.load(open(D / "bursts.json")):
        p = f["properties"]
        t = {v: k for k, v in BID.items()}.get(p["burst"]["fullBurstID"])
        if t:
            out.setdefault(t, {})[p["startTime"][:10].replace("-", "")] = p["sceneName"]
    return {t: dict(sorted(v.items())) for t, v in out.items()}


def days(a, b):
    return (dt.datetime.strptime(b, "%Y%m%d") - dt.datetime.strptime(a, "%Y%m%d")).days


def pairs(group):
    """seq2026: neighbours; skip2026: two-step pairs for closure; long2026: ICIMOD window; seqYYYY: neighbours in that summer."""
    S = scenes()
    res = []
    for t, sc in S.items():
        for y in (2026, 2018, 2024, 2025):
            ds = [d for d in sc if d.startswith(str(y)) and not "20260826" <= d <= "20261231"]
            if group == f"seq{y}":
                res += [(t, a, b) for a, b in zip(ds, ds[1:]) if days(a, b) <= 24]
            if group == f"skip{y}":
                res += [(t, a, b) for a, b in zip(ds, ds[2:]) if days(a, b) <= 24]
    if group == "long2026":
        res += [(19, "20260707", "20260824"), (19, "20260707", "20260812"), (19, "20260719", "20260824"),
                (121, "20260702", "20260819"), (121, "20260714", "20260819"), (85, "20260629", "20260816"),
                (85, "20260711", "20260816")]
    if group == "post2026":  # spans the failure: used only to map its footprint
        res += [(19, "20260824", "20260905"), (121, "20260819", "20260831"), (85, "20260816", "20260828")]
    return S, res


if __name__ == "__main__":
    mode, groups = sys.argv[1], sys.argv[2:]
    jf = D / "jobs.json"
    done = json.load(open(jf)) if jf.exists() else {}
    if mode == "costs":
        c = get(f"{API}/costs").json()
        print([x for x in c if "BURST" in json.dumps(x)])
        raise SystemExit
    todo = []
    for g in groups:
        S, ps = pairs(g)
        for t, a, b in ps:
            k = f"T{t:03d}_{a}_{b}"
            if k not in done and k not in [x[0] for x in todo]:
                todo.append((k, S[t][a], S[t][b]))
    print(len(todo), "pairs to send;", [x[0] for x in todo][:60])
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        body = {"jobs": [{"name": k, "job_type": "INSAR_ISCE_BURST",
                          "job_parameters": {"granules": [a, b], "looks": "5x1", "apply_water_mask": False}}
                         for k, a, b in chunk], "validate_only": mode != "submit"}
        r = get(f"{API}/jobs", method="POST", json=body, timeout=120)
        print(r.status_code, r.text[:300] if r.status_code != 200 else "ok")
        if r.status_code != 200:
            break
        if mode == "submit":
            for j in r.json()["jobs"]:
                done[j["name"]] = {"job_id": j["job_id"], "cost": j.get("credit_cost")}
            json.dump(done, open(jf, "w"), indent=0)
