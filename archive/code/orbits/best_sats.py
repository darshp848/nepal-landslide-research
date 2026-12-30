"""Single satellites that see at least 60 % of the failed slope well AND return to the same view within 14 days (needed to measure movement).
usage: python -X utf8 code/orbits/best_sats.py   (after terrain.py, which stores the share seen for every view)"""
import csv, json, re, sys
sys.path.insert(0, "code/orbits")
import passes as P
V = {tuple(map(int, k.split(","))): v for k, v in json.load(open("data/orbits/views.json")).items()}
rows = []
for name, (pat, lo, hi, sides, band) in P.SPEC.items():
    for n, a, b in P.tles():
        if not re.search(pat, n):
            continue
        p = P.passes(a, b); best = None
        for q in p:
            if not (lo <= q[1] <= hi and q[3] in sides):
                continue
            s = V[round(q[1] / 4) * 4, round(q[2] / 10) * 10 % 360][2]
            z = [w[0] - q[0] for w in p if w[4] == q[4] and w[0] > q[0] + .5 and abs(w[5] - q[5]) < .2]
            if s >= .6 and z and (best is None or (round(min(z)), -s) < best[:2]):
                best = (round(min(z)), -s, q[1], q[2])
        if best:
            rows.append(dict(constellation=name, satellite=n, inclination=round(float(b[8:16]), 1), repeat_days=best[0], scar_seen_pct=round(-100 * best[1]), incidence=round(best[2], 1), looking=round(best[3])))
rows.sort(key=lambda r: (r["repeat_days"], -r["scar_seen_pct"]))
with open("data/orbits/best_satellites.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
print(len(rows), "satellites qualify;", {c: sum(r["constellation"] == c for r in rows) for c in dict.fromkeys(r["constellation"] for r in rows)})
for r in rows[:26]:
    print(" | ".join(str(v) for v in r.values()))
print("ICEYE satellites that return to the same view, whatever the angle to the slope:")
for n, a, b in P.tles():
    if n.startswith("ICEYE"):
        p = P.passes(a, b); out = []
        for q in p:
            z = [w[0] - q[0] for w in p if w[4] == q[4] and w[0] > q[0] + .5 and abs(w[5] - q[5]) < .2]
            if 20 <= q[1] <= 40 and z:
                out.append((round(min(z)), round(q[1]), round(q[2]), round(100 * V[round(q[1] / 4) * 4, round(q[2] / 10) * 10 % 360][2])))
        if out:
            print(" ", n, "incl", b[8:14].strip(), "(days, angle, looking, % of failed slope seen)", sorted(set(out))[:3])
