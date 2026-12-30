# Convert one local PDF to text with pypdf (no network). Usage: python -I catA_pdf2txt.py in.pdf out.txt
import sys
from pypdf import PdfReader
r = PdfReader(sys.argv[1])
parts = []
for p in r.pages[:40]:
    try:
        parts.append(p.extract_text() or "")
    except Exception as e:
        parts.append("[page failed: %s]" % e)
open(sys.argv[2], "w", encoding="utf-8").write("SOURCE %s\n\n" % (sys.argv[3] if len(sys.argv) > 3 else "") + "\n".join(parts))
print(len(r.pages), "pages", sum(len(x) for x in parts), "chars")
