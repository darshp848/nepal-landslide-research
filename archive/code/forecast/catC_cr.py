"""Crossref bibliographic search: print top hits (DOI, year, journal, first author, title) for each query.
Usage: python catC_cr.py "query one" "query two" ...
"""
import sys, json, urllib.request, urllib.parse, concurrent.futures as cf

UA = {"User-Agent": "Mozilla/5.0 (research-catalogue-script)"}


def q(s):
    url = "https://api.crossref.org/works?rows=4&select=DOI,title,issued,container-title,author&query.bibliographic=" + urllib.parse.quote(s)
    import time
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                items = json.loads(r.read().decode("utf-8", "replace"))["message"]["items"]
            break
        except Exception as e:
            err = e
            time.sleep(3 + 3 * k)
    else:
        return "## %s\n  FAIL %s" % (s, err)
    out = ["## " + s]
    for it in items:
        out.append("  %s | %s | %s | %s | %s" % (
            it.get("DOI"), (it.get("issued", {}).get("date-parts") or [[""]])[0][0],
            (it.get("container-title") or [""])[0][:40],
            ", ".join(a.get("family", "") for a in it.get("author", [])[:3]),
            (it.get("title") or [""])[0][:150]))
    return "\n".join(out)


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(2) as ex:
        for r in ex.map(q, sys.argv[1:]):
            print(r.encode("ascii", "replace").decode())
