"""Print context windows around regex hits in a saved text file.
Usage: python catC_grep.py <file> <regex> [width] [maxhits]
"""
import sys, re
p, rx = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 250
mx = int(sys.argv[4]) if len(sys.argv) > 4 else 12
t = open(p, encoding="utf-8").read()
last = -1
n = 0
for m in re.finditer(rx, t, flags=re.I):
    if m.start() < last:
        continue
    s, e = max(0, m.start() - w), min(len(t), m.end() + w)
    print("...", t[s:e].replace("\n", " "), "...\n")
    last = e
    n += 1
    if n >= mx:
        break
print("[%d hits shown, file %d chars]" % (n, len(t)))
