"""Fetch a TSV list (path-relative-to-project<TAB>url), one request at a time inside net_slot(), via .part then rename.
usage: python code/runlocal.py code/papers/fetch.py list.tsv        (skips finished files; *.pdf must start with %PDF)"""
import sys, os, pathlib, subprocess
sys.path.insert(0, "./code")
sys.stdout.reconfigure(encoding="utf-8")
from netcap import net_slot
R = pathlib.Path("."); T = R / "data/papers/txt"; T.mkdir(parents=True, exist_ok=True)
for l in pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if "\t" not in l: continue
    n, u = l.split("\t"); p = R / n
    if p.exists() and p.stat().st_size: print("HAVE", n); continue
    p.parent.mkdir(parents=True, exist_ok=True); q = R / "data/papers/dl" / (p.name + ".part")
    with net_slot():
        c = subprocess.run(["curl", "-sL", "-m", "60", "-A", "Mozilla/5.0", u, "-o", str(q), "-w", "%{http_code}"], capture_output=True, text=True).stdout
    b = q.read_bytes()[:1024] if q.exists() else b""
    if c != "200" or (p.suffix == ".pdf" and b"%PDF" not in b):
        print("NO", c, n, b[:70]); q.unlink(missing_ok=True); continue
    os.replace(q, p); w = ""
    if p.suffix == ".pdf":
        t = T / (p.stem + ".txt"); subprocess.run(["pdftotext", str(p), str(t)], capture_output=True)
        w = f"{len(t.read_text(encoding='utf-8', errors='replace').split())} words"
    print("OK", n, p.stat().st_size // 1024, "kB", w, flush=True)
