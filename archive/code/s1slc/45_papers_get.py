"""Fetch open-access papers whose figures map the scars. One file per line of papers.txt: name<space>url. Text is extracted beside the PDF."""
import pathlib
import subprocess
import sys

import requests

sys.path.insert(0, "./code")
from netcap import net_slot  # noqa: E402

P = pathlib.Path("./data/s1slc/coh/papers")
P.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (compatible; python-requests)"}
for line in (P / "papers.txt").read_text().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    name, url = line.split(maxsplit=1)
    f = P / f"{name}.pdf"
    if f.exists():
        continue
    try:
        with net_slot():
            r = requests.get(url, headers=H, timeout=60)
        if r.status_code != 200 or r.content[:4] != b"%PDF":
            print(name, "no pdf", r.status_code, r.headers.get("content-type"), r.url[:120])
            continue
        f.write_bytes(r.content)
        subprocess.run(["C:/Program Files/Git/mingw64/bin/pdftotext.exe", "-layout", str(f), str(f.with_suffix(".txt"))], check=False)
        print(name, len(r.content))
    except Exception as e:  # noqa: BLE001
        print(name, type(e).__name__, str(e)[:120])
