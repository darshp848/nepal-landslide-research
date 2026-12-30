"""Download open PDFs / HTML pages and save plain text; delete the PDF afterwards.
Usage: python catB_pdf.py <outdir> name=url [name=url ...]
"""
import sys, os, re, html, io, concurrent.futures as cf
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) research-catalogue-script", "Accept": "*/*"}


def one(arg, outdir):
    name, url = arg.split("=", 1)
    out = os.path.join(outdir, name + ".txt")
    try:
        r = requests.get(url, headers=UA, timeout=60, allow_redirects=True, stream=True)
        data = b""
        for ch in r.iter_content(1 << 16):
            data += ch
            if len(data) > 40_000_000:
                break
        ct = r.headers.get("content-type", "")
        if data[:5] == b"%PDF-":
            from pypdf import PdfReader
            rd = PdfReader(io.BytesIO(data))
            txt = "\n".join((p.extract_text() or "") for p in rd.pages)
            kind = "pdf %dp" % len(rd.pages)
        else:
            t = data.decode(r.encoding or "utf-8", "replace")
            t = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", t)
            txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
            kind = "html"
        with open(out, "w", encoding="utf-8") as f:
            f.write("URL %s\nFINAL %s\n\n%s" % (url, r.url, txt))
        return "%s: %s status=%s ct=%s %d chars final=%s" % (name, kind, r.status_code, ct, len(txt), r.url)
    except Exception as e:
        return "%s: FAIL %r" % (name, e)


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(lambda a: one(a, outdir), sys.argv[2:]):
            print(r.encode("ascii", "replace").decode())
