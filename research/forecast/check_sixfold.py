"""Own check on Preonzo: does 'six times the usual speed for the month' ring a week ahead when measured every N days?

Usual speed: median of that calendar month's speeds in earlier years (two or more). Both cracks must agree.
"""
import csv
import datetime as dt
import pathlib
import statistics as st
import sys

R = pathlib.Path(__file__).resolve().parents[2]
FALL = dt.date(2012, 5, 15)
rows = {}
for r in csv.DictReader(open(R / "data/astra_episodes/evidence/preonzo_daily.csv", encoding="utf-8")):
    v = [float(r[k]) if r[k] not in ("", "nan") else None for k in ("crack_1", "crack_2")]
    if None not in v:
        rows[dt.date.fromisoformat(r["date"])] = v
days = sorted(d for d in rows if d < FALL)
print("days with both cracks:", len(days), days[0], "to", days[-1])
MULT = [float(x) for x in sys.argv[1:]] or [3, 6, 10]
for step in (1, 6, 12, 24):
    for mult in MULT:
        leads, falses, years = [], [], []
        for phase in range(step):
            span = 7 if step == 1 else step
            pick = [d for d in days if (d - days[0]).days % step == phase]
            sp = []
            for d in pick:
                a = d - dt.timedelta(days=span)
                if a in rows:
                    sp.append((d, [(rows[d][i] - rows[a][i]) / span for i in (0, 1)]))
            on, last, starts, scored = False, None, [], 0
            for d, v in sp:
                past = [w for e, w in sp if e.month == d.month and e.year < d.year]
                yrs = {e.year for e, w in sp if e.month == d.month and e.year < d.year}
                if len(yrs) < 2:
                    continue
                scored += step
                hit = all(st.median(p[i] for p in past) > 0 and v[i] >= mult * st.median(p[i] for p in past) for i in (0, 1))
                if hit:
                    if last is None or (d - last).days > 30:
                        starts.append(d)
                    last = d
            true = [(FALL - s).days for s in starts if 0 < (FALL - s).days <= 90]
            leads.append(max(true) if true else 0)
            falses.append(sum((FALL - s).days > 90 for s in starts))
            years.append(scored / 365.25)
        print(f"every {step:2d} days, x{mult:g}: warned a week ahead in {sum(x >= 7 for x in leads)} of {step} schedules, "
              f"lead median {st.median(leads):g} (lowest {min(leads)}), false starts per year {sum(falses) / sum(years):.2f}")
