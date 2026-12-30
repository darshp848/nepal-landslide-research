"""Check every DOI in the catalogue against Crossref (falls back to doi.org handle API for DataCite DOIs), one request
at a time through net_slot. Resumable: results cached in data/forecast/doi_check.json.
Run: python code/runlocal.py code/forecast/verify_dois.py [max_new]
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, "./code")
from netcap import net_slot

D = "./data/forecast/"
UA = {"User-Agent": "catalogue-doi-check/0.1"}
recs = json.load(open(D + "catalogue.json", encoding="utf-8"))
dois = {}
for r in recs:
    for s in r.get("sources") or []:
        d = (s.get("doi") or "").strip().replace("https://doi.org/", "")
        if d:
            dois.setdefault(d, []).append((r["id"], s.get("cite", "")))
path = D + "doi_check.json"
res = json.load(open(path)) if os.path.exists(path) else {}
maxnew = int(sys.argv[1]) if len(sys.argv) > 1 else 70
t0 = time.time()
new = 0
for d in dois:
    if d in res or new >= maxnew or time.time() - t0 > 100:
        continue
    out = {"status": "error"}
    try:
        with net_slot():
            req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(d, safe="/"), headers=UA)
            with urllib.request.urlopen(req, timeout=15) as f:
                m = json.load(f)["message"]
        out = {"status": "crossref", "title": (m.get("title") or [""])[0][:140],
               "journal": (m.get("container-title") or [""])[0], "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
               "first_author": (m.get("author") or [{}])[0].get("family", "")}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            try:
                with net_slot():
                    req = urllib.request.Request("https://doi.org/api/handles/" + urllib.parse.quote(d, safe="/"), headers=UA)
                    with urllib.request.urlopen(req, timeout=15) as f:
                        h = json.load(f)
                out = {"status": "resolves_not_crossref" if h.get("responseCode") == 1 else "not_found"}
            except Exception as e2:
                out = {"status": "not_found", "err": str(e2)[:80]}
        else:
            out = {"status": "error", "err": "HTTP %d" % e.code}
    except Exception as e:
        out = {"status": "error", "err": str(e)[:80]}
    res[d] = out
    new += 1
    json.dump(res, open(path + ".part", "w"), indent=1)
    os.replace(path + ".part", path)
    time.sleep(0.3)
print("unique DOIs %d, checked %d, remaining %d" % (len(dois), len(res), len(dois) - len(res)))
import collections
print(dict(collections.Counter(v["status"] for v in res.values())))
for d, v in res.items():
    if v["status"] != "crossref":
        print("PROBLEM", d, v, dois.get(d, [("?", "")])[0])
    else:
        print("%-42s %s | %s %s | cat: %s" % (d[:42], v["first_author"], v["journal"][:30], v["year"], dois[d][0][1][:50]))
