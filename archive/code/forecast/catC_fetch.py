"""Fetch open full text (Europe PMC) or abstract (OpenAlex / Crossref) for a DOI and save plain text.
Usage: python catC_fetch.py <outdir> <doi> [<doi> ...]
"""
import sys, re, json, html, urllib.request, urllib.parse, concurrent.futures as cf, os

UA = {"User-Agent": "Mozilla/5.0 (research-catalogue-script)"}


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def strip(xml):
    xml = re.sub(r"<(ref-list|back)[\s\S]*?</\1>", " ", xml)
    t = re.sub(r"<[^>]+>", " ", xml)
    return re.sub(r"\s+", " ", html.unescape(t))


def one(doi, outdir):
    slug = re.sub(r"[^A-Za-z0-9]+", "_", doi)
    out = os.path.join(outdir, slug + ".txt")
    info = []
    text = ""
    try:
        q = urllib.parse.quote('DOI:"%s"' % doi)
        j = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%s&format=json&resultType=core" % q))
        res = j.get("resultList", {}).get("result", [])
        if res:
            r = res[0]
            info.append("EPMC title: %s | %s %s | pmcid=%s" % (r.get("title"), r.get("journalInfo", {}).get("journal", {}).get("title"), r.get("pubYear"), r.get("pmcid")))
            if r.get("abstractText"):
                text += "ABSTRACT(EPMC): " + strip(r["abstractText"]) + "\n\n"
            if r.get("pmcid"):
                try:
                    x = get("https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % r["pmcid"], 60)
                    text += "FULLTEXT(EPMC):\n" + strip(x)
                    info.append("fulltext ok %d chars" % len(x))
                except Exception as e:
                    info.append("fulltext fail %s" % e)
    except Exception as e:
        info.append("epmc fail %s" % e)
    if "FULLTEXT" not in text:
        try:
            j = json.loads(get("https://api.openalex.org/works/https://doi.org/" + doi))
            inv = j.get("abstract_inverted_index") or {}
            pos = {}
            for w, ps in inv.items():
                for p in ps:
                    pos[p] = w
            ab = " ".join(pos[k] for k in sorted(pos))
            info.append("OpenAlex title: %s | %s | oa=%s | oa_url=%s" % (j.get("title"), j.get("publication_year"), j.get("open_access", {}).get("oa_status"), j.get("open_access", {}).get("oa_url")))
            for loc in j.get("locations", []):
                if loc.get("is_oa"):
                    info.append("  oa loc: %s | pdf=%s" % (loc.get("landing_page_url"), loc.get("pdf_url")))
            if ab:
                text += "ABSTRACT(OpenAlex): " + ab + "\n"
        except Exception as e:
            info.append("openalex fail %s" % e)
    try:
        j = json.loads(get("https://api.crossref.org/works/" + urllib.parse.quote(doi)))["message"]
        info.append("Crossref: %s | %s | %s | %s" % (j.get("title", [""])[0], (j.get("container-title") or [""])[0], j.get("issued", {}).get("date-parts"), ", ".join(a.get("family", "") for a in j.get("author", [])[:4])))
    except Exception as e:
        info.append("crossref fail %s" % e)
    with open(out, "w", encoding="utf-8") as f:
        f.write("DOI %s\n%s\n\n%s" % (doi, "\n".join(info), text))
    return "%s -> %s (%d chars)\n  %s" % (doi, out, len(text), "\n  ".join(info))


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda d: one(d, outdir), sys.argv[2:]):
            print(r)
