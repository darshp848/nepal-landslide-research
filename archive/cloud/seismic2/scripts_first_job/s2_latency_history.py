"""Latency today (how old is the newest sample) and archive history: 1-minute probes, day 15 of each month (10:00 UTC)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import concurrent.futures as cf, csv
L = [("NK","KKN","","BHZ","IRIS"),("IO","EVN","","HHZ","IRIS"),("NQ","KTNP2","01","HNZ","IRIS"),("NQ","KNSET","01","HNZ","IRIS"),
     ("IN","SHL","","HHZ","IRIS"),("IC","LSA","00","BHZ","IRIS"),("IC","LSA","10","BHZ","IRIS"),("21","UT60","00","HHZ","IRIS"),
     ("K5","WANG","","HHZ","IRIS"),("AM","R3B1E","00","EHZ","RS"),("AM","RE497","00","EHZ","RS"),("AM","RA5AB","00","SHZ","RS"),("AM","R9445","00","EHZ","RS")]
now = T()
print("now", now)
rows = []
def lat(j):
    n, s, l, ch, c = j
    p = dict(net=n, sta=s, loc=l or "--", cha=ch, start=(now - 7200).isoformat()[:19], end=(now + 60).isoformat()[:19], nodata="204")
    try:
        with _sem[c]: r = S.get(BASE[c] + "dataselect/1/query", params=p, timeout=60)
        t1 = T()
        if r.status_code == 200 and r.content:
            st = read(io.BytesIO(r.content)); return j, f"newest sample {t1 - max(x.stats.endtime for x in st):.0f} s old"
        return j, f"HTTP {r.status_code}"
    except Exception as e: return j, type(e).__name__
with cf.ThreadPoolExecutor(4) as ex:
    for j, m in ex.map(lat, L): print("LAT", *j, m, flush=True); rows.append([*j, "latency", m])
def probe(a):
    (n, s, l, ch, c), y, m = a
    b, msg = raw(n, s, l, ch, f"{y}-{m:02d}-15T10:00:00", f"{y}-{m:02d}-15T10:01:00", c=c, timeout=40, tries=2)
    return (n, s, l), y, m, "X" if b else ("." if msg == "nodata" else "?")
jobs = [(j, y, m) for j in L for y in range(2018, 2027) for m in range(1, 13) if j[4] == "IRIS"]
jobs += [(j, y, m) for j in L if j[4] == "RS" for y in range(2024, 2027) for m in (6, 7, 8, 9)]
g = {}
with cf.ThreadPoolExecutor(6) as ex:
    for k, y, m, v in ex.map(probe, jobs): g.setdefault((k, y), {})[m] = v
for (k, y), d in sorted(g.items()): 
    if "X" in d.values() or "?" in d.values(): print(*k, y, "".join(d.get(m, " ") for m in range(1, 13)))
csv.writer(open("latency_check.csv", "w", newline="")).writerows([["net","sta","loc","channel","centre","check","result (checked %s UTC)" % now.isoformat()[:16]]] + rows)
print("DONE")
