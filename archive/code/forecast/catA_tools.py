"""Part-A helper.
  python catA_tools.py pdf <outdir> name=url [name=url ...]   download PDF (or HTML) -> <outdir>/<name>.txt, PDF deleted
  python catA_tools.py xref "bibliographic query" [...]        Crossref search, top 5 each
  python catA_tools.py doi <doi> [...]                         Crossref metadata for DOIs (confirm)
"""
import sys, os, re, io, json, html, time, urllib.parse, concurrent.futures as cf
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) research-catalogue-script"}


def pdf_one(arg, outdir):
    name, url = arg.split("=", 1)
    out = os.path.join(outdir, name + ".txt")
    try:
        r = requests.get(url, headers=UA, timeout=60, allow_redirects=True)
        ct = r.headers.get("content-type", "")
        b = r.content
        if r.status_code != 200:
            return "%s: HTTP %s (%s)" % (name, r.status_code, r.url)
        if b[:5] == b"%PDF-" or "pdf" in ct:
            from pypdf import PdfReader
            rd = PdfReader(io.BytesIO(b))
            txt = "\n".join((p.extract_text() or "") for p in rd.pages)
            kind = "pdf %dp" % len(rd.pages)
        else:
            t = b.decode(r.encoding or "utf-8", "replace")
            t = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", t)
            txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
            kind = "html"
        with open(out, "w", encoding="utf-8") as f:
            f.write("SOURCE %s\nFINAL %s\n\n%s" % (url, r.url, txt))
        return "%s: %s, %d chars -> %s" % (name, kind, len(txt), out)
    except Exception as e:
        return "%s: FAIL %r" % (name, e)


def xref(q):
    try:
        r = requests.get("https://api.crossref.org/works", params={"query.bibliographic": q, "rows": 5,
                         "select": "DOI,title,container-title,issued,author"}, headers=UA, timeout=40)
        its = r.json()["message"]["items"]
    except Exception as e:
        return "Q: %s\n  FAIL %r" % (q, e)
    L = ["Q: " + q]
    for j in its:
        L.append("  %s | %s | %s | %s | %s" % (j.get("DOI"), (j.get("title") or [""])[0][:140], (j.get("container-title") or [""])[0],
                 j.get("issued", {}).get("date-parts", [[""]])[0][0], ", ".join(a.get("family", "") for a in j.get("author", [])[:3])))
    return "\n".join(L)


def doi(d):
    for k in range(3):
        try:
            r = requests.get("https://api.crossref.org/works/" + urllib.parse.quote(d), headers=UA, timeout=40)
            if r.status_code == 429:
                time.sleep(3 + 3 * k)
                continue
            if r.status_code != 200:
                return "%s: HTTP %s" % (d, r.status_code)
            j = r.json()["message"]
            return "%s | %s | %s | %s | %s" % (d, (j.get("title") or [""])[0][:160], (j.get("container-title") or [""])[0],
                   j.get("issued", {}).get("date-parts"), ", ".join(a.get("family", "") for a in j.get("author", [])[:4]))
        except Exception as e:
            err = repr(e)
    return "%s: FAIL" % d


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode = sys.argv[1]
    if mode == "pdf":
        outdir = sys.argv[2]
        os.makedirs(outdir, exist_ok=True)
        with cf.ThreadPoolExecutor(6) as ex:
            for r in ex.map(lambda a: pdf_one(a, outdir), sys.argv[3:]):
                print(r)
    elif mode == "xref":
        with cf.ThreadPoolExecutor(3) as ex:
            for r in ex.map(xref, sys.argv[2:]):
                print(r)
    elif mode == "doi":
        with cf.ThreadPoolExecutor(3) as ex:
            for r in ex.map(doi, sys.argv[2:]):
                print(r)
