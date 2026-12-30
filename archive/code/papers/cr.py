"""Crossref search, one request at a time with retry. usage: cr.py [--from YYYY-MM-DD] [-n rows] q1 q2 ...
A query starting with A: searches author names instead of titles."""
import sys, json, urllib.request, urllib.parse, re, time
sys.stdout.reconfigure(encoding="utf-8")
a = sys.argv[1:]; frm = None; n = 8
while a and a[0].startswith("-"):
    if a[0] == "--from": frm = a[1]
    if a[0] == "-n": n = int(a[1])
    a = a[2:]
def go(q):
    p = {"rows": n, "select": "DOI,title,author,issued,container-title,type,publisher"}
    p["query.author" if q.startswith("A:") else "query.bibliographic"] = q.removeprefix("A:")
    if frm: p["filter"] = "from-created-date:" + frm
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen("https://api.crossref.org/works?" + urllib.parse.urlencode(p), timeout=40))["message"]["items"]
        except Exception as e:
            err = e; time.sleep(4 * (k + 1))
    return err
for q in a:
    it = go(q); print("\n##", q)
    if isinstance(it, Exception): print("ERR", it); continue
    for w in it:
        L = w.get("author", [])
        if q.startswith("A:") and not any(q[2:].split()[-1].lower() in x.get("family", "").lower() for x in L): continue
        au = ", ".join(x.get("family", x.get("name", "")) for x in L[:4]) + (f" +{len(L)-4}" if len(L) > 4 else "")
        y = w.get("issued", {}).get("date-parts", [[None]])[0]
        t = re.sub(r"\s+", " ", (w.get("title") or ["?"])[0])
        print("-", w["DOI"], "|", "-".join(map(str, y)), "|", t[:150], "|", au, "|", (w.get("container-title") or [w.get("publisher", "")])[0])
    time.sleep(1.5)
