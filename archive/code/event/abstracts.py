"""Print Crossref abstracts for the DOIs given (suffix match)."""
import json, re, sys, html
A = json.load(open("./data/event/crossref_all.json"))
for s in sys.argv[1:]:
    for it in A:
        if it["DOI"].lower().endswith(s.lower()):
            ab = html.unescape(re.sub(r"<[^>]+>", " ", it.get("abstract", "NO ABSTRACT")))
            print("##", it["DOI"], "|", (it.get("title") or [""])[0], "\n", re.sub(r"\s+", " ", ab), "\n")
