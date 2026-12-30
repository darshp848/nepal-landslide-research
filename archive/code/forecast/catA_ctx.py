# Print text windows around regex hits in a cached text file (no network).
# Usage: python catA_ctx.py FILE "regex" [before=150] [after=350] [max=25]
import re, sys
f, pat = sys.argv[1], sys.argv[2]
b = int(sys.argv[3]) if len(sys.argv) > 3 else 150
a = int(sys.argv[4]) if len(sys.argv) > 4 else 350
mx = int(sys.argv[5]) if len(sys.argv) > 5 else 25
t = open(f, encoding="utf-8", errors="replace").read()
t = re.sub(r"\s+", " ", t)
last = -1
n = 0
for m in re.finditer(pat, t, flags=re.I):
    if m.start() < last:
        continue
    s, e = max(0, m.start() - b), min(len(t), m.end() + a)
    sys.stdout.buffer.write(("[%d] ...%s...\n" % (m.start(), t[s:e])).encode("utf-8", "replace"))
    last = e
    n += 1
    if n >= mx:
        break
print("hits shown:", n, "len", len(t))
