import csv, sys

rows = list(csv.reader(sys.stdin))[1:]  # supplied CSV including header

def audit(row, days=120, projection=.20):
    rate, n, d, p, pred, plane, ring, controls, q, shifts, lo, hi = (
        float(x or "nan") for x in row[2:]
    )
    expected = 10 * rate * p * d / 365.25
    gates = (
        n >= 8 and d >= days,
        abs(p) >= projection,
        controls >= 4 and shifts == 4,
        abs(pred) > q,
        all(pred * x > 0 for x in (plane, ring, lo, hi)),
        abs(plane - pred) <= q,
    )
    passed = next((i for i, ok in enumerate(gates) if not ok), 6)
    flag = passed >= 2 and abs(plane) > 3 * abs(expected)
    ratios = (plane / expected, ring / expected) if flag else ("", "")
    return passed, expected, ratios

labels = "coverage projection support P90 sign residual pass".split()
for row in rows:
    g, expected, ratios = audit(row)
    print(*row[:2], labels[g], expected, *ratios, sep=",")

for days in (120, 90):
    for p in (.20, .15):
        for track in ("048", "098", "149", "170", "all"):
            results = [audit(r, days, p) for r in rows if track in (r[1], "all")]
            counts = [sum(g >= i for g, _, _ in results) for i in range(1, 7)]
            print(days, p, track, *counts, sum(a != "" for _, _, (a, _) in results))
