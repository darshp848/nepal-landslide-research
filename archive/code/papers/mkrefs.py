"""Build notes/references.csv and papers/index.csv from data/papers/refs.psv; checks columns, files and duplicate DOIs.
usage: python code/runlocal.py code/papers/mkrefs.py"""
import csv, pathlib, subprocess, hashlib, collections
R = pathlib.Path(".")
NO_SCITE = {"10.4408/ijege.2013-06.b-22", "10.3390/rs0004755568"}          # registered at doi.org, no Scite record (23 Dec 2026)
rows = [l.split("|") for l in (R / "data/papers/refs.psv").read_text(encoding="utf-8").splitlines() if l.strip()]
head, rows = rows[0], rows[1:]
for r in rows:
    assert len(r) == len(head), (len(r), r[0])
D = [dict(zip(head, r)) for r in rows]
dup = [k for k, v in collections.Counter(d["doi"].lower() for d in D if d["doi"]).items() if v > 1]
assert not dup, dup
for d in D:
    d["doi_check"] = "no DOI" if not d["doi"] else "registered, not in Scite" if d["doi"].lower() in NO_SCITE else "verified in Scite"
    if d["file"]:
        p = R / "papers" / d["file"]
        assert p.exists(), p
        d["file"] = "papers/" + d["file"]
cols = ["key", "group", "year", "title", "doi", "doi_check", "status", "read", "file", "method_and_data", "precursor_and_lead_time", "limits_stated"]
with open(R / "notes/references.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(D)
by = {d["file"]: d for d in D if d["file"]}
out, un = [], []
for p in sorted((R / "papers").glob("*.pdf")):
    n = "papers/" + p.name; d = by.get(n, {})
    if not d: un.append(n)
    info = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True, errors="replace")
    pages = next((l.split()[-1] for l in info.stdout.splitlines() if l.startswith("Pages:")), "")
    out.append([n, d.get("title", ""), d.get("year", ""), d.get("doi", ""), d.get("status", ""), d.get("read", ""), pages, p.stat().st_size,
                "ok" if info.returncode == 0 and pages else "DAMAGED", hashlib.md5(p.read_bytes()).hexdigest()])
with open(R / "papers/index.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["file", "title", "year", "doi", "status", "read", "pages", "bytes", "opens", "md5"]); w.writerows(out)
c = collections.Counter
print(len(D), "references;", sum(bool(d["doi"]) for d in D), "with DOI;", dict(c(d["doi_check"] for d in D)))
print(dict(c(d["status"] for d in D))); print("full text read:", sum(d["read"].startswith("full text") for d in D))
print(len(out), "PDFs in index;", sum(r[8] == "ok" for r in out), "ok; without a reference row:", un)
