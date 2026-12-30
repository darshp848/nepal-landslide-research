"""pdf -> text (local only, no network). usage: python -I catC_pdf2txt.py in.pdf out.txt
Then: python -I catC_pdf2txt.py --grep out.txt word1 word2 ...  prints +-250 chars around each hit (max 12 per word)."""
import sys, re, os


def conv(src, dst):
    from pypdf import PdfReader
    r = PdfReader(src)
    parts = []
    for p in r.pages:
        try:
            parts.append(p.extract_text() or "")
        except Exception as e:  # noqa
            parts.append("")
    t = "\n".join(parts)
    with open(dst + ".part", "w", encoding="utf-8") as f:
        f.write(t)
    os.replace(dst + ".part", dst)
    print(len(r.pages), "pages", len(t), "chars")


def grep(path, words, w=200, mx=4):
    t = open(path, encoding="utf-8").read()
    t = re.sub(r"\s+", " ", t)
    for word in words:
        n = 0
        last = -10**9
        for m in re.finditer(word, t, flags=re.I):
            if m.start() - last < w:
                continue
            last = m.start()
            n += 1
            if n > mx:
                break
            s = t[max(0, m.start() - w): m.end() + w]
            print("[%s] ...%s..." % (word, s.encode("ascii", "replace").decode()))
        print("== %s: %d shown" % (word, min(n, mx)))


if __name__ == "__main__":
    if sys.argv[1] == "--grep":
        grep(sys.argv[2], sys.argv[3:])
    else:
        conv(sys.argv[1], sys.argv[2])
