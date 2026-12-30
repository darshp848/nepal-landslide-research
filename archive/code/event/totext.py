"""Convert saved HTML pages to plain text (stdlib only)."""
import sys, re, html, glob, os
from html.parser import HTMLParser
SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "button"}
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "br", "section", "figcaption", "td", "th"}
class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.o = []; s.k = 0
    def handle_starttag(s, t, a):
        if t in SKIP: s.k += 1
        if t in BLOCK: s.o.append(" | " if t in ("td", "th") else "\n")
    def handle_endtag(s, t):
        if t in SKIP and s.k: s.k -= 1
        if t in BLOCK and t not in ("td", "th"): s.o.append("\n")
    def handle_data(s, d):
        if not s.k: s.o.append(re.sub(r"\s+", " ", d))
for f in [g for a in sys.argv[1:] for g in glob.glob(a)]:
    p = P(); p.feed(open(f, encoding="utf8", errors="replace").read())
    t = "".join(p.o); t = re.sub(r"[ \t]+", " ", t); t = re.sub(r"\n\s*\n+", "\n", t)
    open(os.path.splitext(f)[0] + ".txt", "w", encoding="utf8").write(t)
    print(os.path.basename(f), len(t))
