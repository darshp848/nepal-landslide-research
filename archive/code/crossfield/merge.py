"""Merge the tracks' cross-field lists into one table and look every DOI up at doi.org (title, year, container).
usage: python -X utf8 code/crossfield/merge.py
Requests carry a generic client name and no personal details."""
import csv, difflib, json, pathlib, re, time, urllib.parse, urllib.request
N = pathlib.Path("notes")
SKIP = {"crossfield_forecastsim.csv", "crossfield_merged.csv"}   # replaced by _v2; own output
PICK = {"paper": ["paper", "title"], "what": ["what_it_does", "what", "method"], "why": ["why_it_carries_over", "why_it_should_carry_over", "why_carries_over", "why", "transfers_because"],
        "break": ["assumption_that_could_break", "could_break", "may_fail_because"], "test": ["smallest_open_data_test", "smallest_test_on_our_data", "smallest_test", "first_test"],
        "hours": ["effort_person_hours_my_estimate", "effort_person_hours", "effort_hours", "hours"], "read": ["read_in_full", "read_full", "read"],
        "used": ["already_used_on_landslides_or_in_seismology", "already_used_on_landslides_or_radar", "already_used_here", "already_used", "used_on_landslides"],
        "code": ["code", "code_url", "code_licence"], "outcome": ["outcome"], "status": ["status"]}


def lookup(doi):
    q = urllib.request.Request("https://doi.org/" + urllib.parse.quote(doi, safe="/().;:_-"), headers={"Accept": "application/vnd.citationstyles.csl+json", "User-Agent": "doi-check/1.0"})
    for k in range(3):
        try:
            with urllib.request.urlopen(q, timeout=40) as r:
                j = json.loads(r.read().decode("utf-8", "replace"))
            t = j.get("title") or ""
            y = ((j.get("issued") or {}).get("date-parts") or [[None]])[0][0]
            return {"title": t[0] if isinstance(t, list) and t else t, "year": y, "in": j.get("container-title") or j.get("publisher") or "", "first": ((j.get("author") or [{}])[0]).get("family", "")}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"error": "not found"}
            time.sleep(3 * 2 ** k)
        except Exception as e:  # noqa: BLE001
            err = type(e).__name__; time.sleep(3 * 2 ** k)
    return {"error": "no answer"}


rows, cache = [], pathlib.Path("data/crossfield_doi.json")
known = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
for f in sorted(N.glob("crossfield_*.csv")):
    if f.name in SKIP:
        continue
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        o = {"track": f.stem.replace("crossfield_", "").replace("_v2", ""), "rank": r.get("rank", ""), "field": r["field"], "bottleneck": r.get("bottleneck", "")}
        o.update({k: next((r[c].strip() for c in v if r.get(c)), "") for k, v in PICK.items()})
        m = re.search(r"10\.\d{4,9}/[^\s;,\"<>]+", r.get("doi", "") or "")
        o["doi"] = m.group(0).rstrip(").") if m and m.group(0).count("(") < m.group(0).count(")") else (m.group(0).rstrip(".") if m else "")
        rows.append(o)
clean = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower())  # noqa: E731
for o in rows:
    d = o["doi"]
    if d and d not in known:
        known[d] = lookup(d); time.sleep(.4)
    j = known.get(d, {"error": "no DOI given"})
    o["doi_title"], o["doi_year"], o["doi_first"] = j.get("title", ""), j.get("year", ""), j.get("first", "")
    a, b = set(clean(o["paper"]).split()), set(clean(j.get("title", "")).split())
    share = len(a & b) / max(1, len(b))
    o["check"] = j.get("error") or ("ok" if share >= .6 or (j.get("first") and clean(j["first"]).strip() in clean(o["paper"])) else f"LOOK ({share:.1f})")
cache.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
seen = {}
for o in rows:
    k = o["doi"].lower() or clean(o["paper"])[:60]
    o["also_in"] = ""
    if k in seen:
        seen[k]["also_in"] += o["track"] + " "; o["duplicate_of"] = seen[k]["track"]
    else:
        seen[k] = o; o["duplicate_of"] = ""
with open(N / "crossfield_merged.csv", "w", newline="", encoding="utf-8-sig") as g:
    w = csv.DictWriter(g, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), "ideas,", len(seen), "different papers")
for o in rows:
    print(f"{o['track'][:9]:9}|{o['rank']:>2}|{o['check']:11}|{o['doi_year']}|{o['field'][:34]:34}|{(o['doi_title'] or o['paper'])[:88]}{' DUP' if o['duplicate_of'] else ''}")
