"""Integrity check of saved event files: PDFs must open and end in %%EOF, HTML must close, nothing may contain NUL runs."""
import pathlib
import subprocess

R = pathlib.Path(".")
for p in sorted((R / "papers/event").glob("*.pdf")):
    b = p.read_bytes()
    r = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True, errors="replace")
    pages = [l.split()[-1] for l in r.stdout.splitlines() if l.startswith("Pages")]
    ok = b[:5] == b"%PDF-" and b"%%EOF" in b[-2048:] and pages and b"\0" * 4096 not in b
    print("OK " if ok else "BAD", p.name, len(b), "pages", pages, "" if ok else r.stderr[:120])
for d in ("data/event/pages", "data/event/html"):
    for p in sorted((R / d).glob("*")):
        if p.suffix not in (".html", ".txt", ".json"):
            continue
        b = p.read_bytes()
        nul = b.count(b"\0")
        closed = p.suffix != ".html" or b"</html>" in b[-4000:].lower()
        if nul or not closed or len(b) < 60:
            print("CHECK", d.split("/")[-1], p.name, len(b), "nul", nul, "closed", closed)
for p in sorted((R / "code/event").glob("*.py")):
    print("code", p.name, "nul", p.read_bytes().count(b"\0"))
