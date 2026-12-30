"""Open every PDF under papers/, read first and last page, and write data/papers/pdf_check.csv."""
import pathlib, subprocess, csv, re, sys, hashlib
sys.stdout.reconfigure(encoding="utf-8")
R = pathlib.Path("."); rows = []
for p in sorted((R / "papers").rglob("*.pdf")):
    b = p.read_bytes(); i = subprocess.run(["pdfinfo", str(p)], capture_output=True)
    m = re.search(rb"Pages:\s+(\d+)", i.stdout); n = int(m[1]) if m else 0; ok = i.returncode == 0 and n > 0 and b"%%EOF" in b[-2048:]
    last = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), str(p), "-"], capture_output=True) if n else None
    ok = ok and last.returncode == 0
    words = len(subprocess.run(["pdftotext", str(p), "-"], capture_output=True).stdout.split()) if n else 0
    rows.append([p.relative_to(R).as_posix(), len(b), n, words, "ok" if ok and words > 100 else "CHECK", hashlib.md5(b).hexdigest()])
with open(R / "data/papers/pdf_check.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["file", "bytes", "pages", "words", "status", "md5"]] + rows)
print(len(rows), "PDFs;", sum(r[4] == "ok" for r in rows), "ok")
for r in rows:
    if r[4] != "ok": print(r)
print(sorted(f"{r[0]} {r[2]}p" for r in rows if "/event/" not in r[0]))
print("zero-byte or .part files:", [str(q) for q in (R / "papers").rglob("*") if q.is_file() and (q.stat().st_size == 0 or q.suffix == ".part")])
