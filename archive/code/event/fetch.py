"""Fetch pages one at a time through the machine-wide download cap. Usage: fetch.py name=url [name=url ...]
Writes data/event/pages/<name> (or papers/event/<name> for .pdf) via .part then rename; HTML also gets a .txt."""
import html
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

R = pathlib.Path(".")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def to_text(raw):
    s = raw.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style|svg|noscript)\b.*?</\1>", " ", s)
    s = re.sub(r"(?i)</(p|div|h\d|li|tr|section)>|<br[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"(?s)<[^>]+>", " ", s))
    return "\n".join(l for l in (re.sub(r"\s+", " ", x).strip() for x in s.splitlines()) if l)


for arg in sys.argv[1:]:
    name, url = arg.split("=", 1)
    out = R / ("papers/event" if name.endswith(".pdf") else "data/event/pages") / name
    try:
        with net_slot():
            # Public data APIs ask scripts to say they are scripts; give them a plain generic client name.
            ua = "landslide-literature-script/1.0 (python-urllib)" if name.endswith(".json") else UA
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=45) as r:
                b, code, want = r.read(), r.status, r.headers.get("Content-Length")
    except Exception as e:
        print(name, "FAILED", type(e).__name__, str(e)[:120])
        continue
    if want and int(want) != len(b):
        print(name, "SHORT READ", len(b), "of", want)
        continue
    if name.endswith(".pdf") and b[:5] != b"%PDF-":
        print(name, "not a PDF", b[:60])
        continue
    part = out.with_name(out.name + ".part")
    part.write_bytes(b)
    part.replace(out)
    n = 0
    if name.endswith(".html"):
        t = to_text(b)
        n = len(t)
        out.with_suffix(".txt").write_text(t, encoding="utf-8")
    print(name, code, len(b), "text", n)
