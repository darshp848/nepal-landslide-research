"""seismic2: fetch every KKN and EVN day of 2020-2026 that is not in the cache yet. Usage: a0_download.py KKN|EVN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
import concurrent.futures as cf
k = {"KKN": ("NK", "KKN", "", "BHZ", "2020-03-01"), "EVN": ("IO", "EVN", "", "HHZ", "2020-06-01")}[sys.argv[1]]
d, D = T(k[4]), []
while d < T("2026-12-23"): D.append(d); d += 86400
def f(d):
    b, m = raw(*k[:4], d, d + 86400, timeout=300, tries=5); return d, len(b or b""), m
t = time.time(); tot = 0; bad = []
with cf.ThreadPoolExecutor(3) as ex:
    for i, (d, n, m) in enumerate(ex.map(f, D)):
        tot += n; bad += [(str(d), m)] if m not in ("ok", "nodata") else []
        if i % 50 == 0: print(i, len(D), str(d)[:10], f"{tot/1e9:.2f} GB {time.time()-t:.0f} s bad {len(bad)}", flush=True)
print("BAD", bad); print("DONE")
