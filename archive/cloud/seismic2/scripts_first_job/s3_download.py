"""Continuous daily files and earthquake windows. Usage: s3_download.py iris|rs"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, concurrent.futures as cf
def days(a, b):
    a, b = T(a), T(b); out = []
    while a < b: out.append(a); a += 86400
    return out
jobs = []
if sys.argv[1] == "iris":
    K = ("NK", "KKN", "", "BHZ")
    jobs += [(K, d, d + 86400) for d in days("2026-08-10", "2026-08-28")]
    U = [("21", s, "00", "HHZ") for s in ("UT17", "UT58", "UT55", "UT56", "UT57", "UT59", "UT60")]
    jobs += [(u, d, d + 86400) for d in days("2026-07-15", "2026-09-10")[::-1] for u in U]
    jobs += [(K, d, d + 86400) for d in days("2026-05-25", "2026-08-10") + days("2026-08-28", "2026-10-16")]
    for y in (2024, 2023, 2022, 2021, 2020): jobs += [(K, d, d + 86400) for d in days(f"{y}-07-01", f"{y}-09-05")]
    for r in csv.DictReader(open(CACHE + "/quakes.csv")):
        t = T(r["time"])
        jobs.append((K, T(int(t.timestamp)) - 1200, T(int(t.timestamp)) + 1500))
    jobs += [(("IO", "EVN", "", "HHZ"), d, d + 86400) for d in days("2026-07-01", "2026-09-15")]
    jobs += [(("IN", "SHL", "", "HHZ"), d, d + 86400) for d in days("2026-07-20", "2026-08-28")]
    jobs += [(("NQ", s, "01", "HNZ"), d, d + 86400) for s in ("KTNP2", "KNSET") for d in days("2026-08-20", "2026-08-28")]
    c, nw = "IRIS", 6
elif sys.argv[1] == "more":
    K = ("NK", "KKN", "", "BHZ")
    for y in (2024, 2023, 2022, 2021, 2020):
        jobs += [(K, d, d + 86400) for d in days(f"{y}-05-25", f"{y}-07-01") + days(f"{y}-09-05", f"{y}-10-16")]
    for s in ("UT60", "UT55"):
        jobs += [(("21", s, "00", "HHZ"), d, d + 86400) for d in days("2024-07-01", "2024-07-08") + days("2023-08-10", "2023-08-17") + days("2026-05-10", "2026-05-17")]
    c, nw = "IRIS", 5
elif sys.argv[1] == "evn":
    jobs += [(("IO", "EVN", "", "HHZ"), d, d + 86400) for d in days("2024-07-01", "2024-10-16") + days("2026-09-15", "2026-10-16")]; c, nw = "IRIS", 5
else:
    jobs += [(("AM", s, "00", "EHZ"), d, d + 86400) for d in days("2026-07-20", "2026-08-28")[::-1] for s in ("R3B1E",)]
    jobs += [(("AM", s, "00", "EHZ"), d, d + 86400) for d in days("2026-08-19", "2026-08-28")[::-1] for s in ("RE497",)]
    c, nw = "RS", 2
def one(j):
    k, a, b = j
    x, m = raw(*k, a, b, c=c, timeout=300, tries=4)
    return j, len(x) if x else 0, m
n = 0; tot = 0; t = time.time(); bad = []
with cf.ThreadPoolExecutor(nw) as ex:
    for j, s, m in ex.map(one, jobs):
        n += 1; tot += s
        if m not in ("ok", "nodata"): bad.append((j, m))
        if n % 25 == 0: print(n, len(jobs), f"{tot/1e6:.0f} MB {time.time()-t:.0f} s bad {len(bad)}", *j[0], str(j[1])[:10], flush=True)
for b in bad: print("BAD", b)
print("DONE")
