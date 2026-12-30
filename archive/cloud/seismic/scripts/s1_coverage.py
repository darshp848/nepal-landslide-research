"""Which listed stations returned samples for 26 Aug 2026 02:30-06:30 UTC. Only sample counts are printed, no amplitudes."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import pickle, csv, concurrent.futures as cf
rows = pickle.load(open(CACHE + "/listed.pkl", "rb"))
jobs, seen = [], set()
for r in rows:
    if r[1] == "SY" or (r[1], r[2]) in seen: continue
    seen.add((r[1], r[2]))
    for b in ("HH", "BH", "EH", "SH", "HN"):
        c = [x for x in r[8].split() if x.split(".")[1].startswith(b)]
        if c:
            jobs.append((r, sorted({x.split(".")[0] for x in c})[0], b + "Z")); break
def one(j):
    r, loc, ch = j
    c = "RS" if r[1] == "AM" else "IRIS"
    t = time.time()
    st, m = stream(r[1], r[2], loc, ch, "2026-08-26T02:30:00", "2026-08-26T06:30:00", c=c, timeout=60, tries=3)
    cov = sum(x.stats.npts * x.stats.delta for x in st) / 14400
    if not cov and r[1] == "IO":
        st, m = stream(r[1], r[2], loc, ch, "2026-08-26T02:30:00", "2026-08-26T06:30:00", c="GFZ", timeout=60, tries=3)
        cov = sum(x.stats.npts * x.stats.delta for x in st) / 14400
    out = [r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], loc, ch, round(cov, 3), st[0].stats.sampling_rate if st else "", len(st), m]
    print(*out[1:3], out[6], *out[8:], round(time.time() - t, 1), flush=True)
    return out
with cf.ThreadPoolExecutor(8) as ex: out = list(ex.map(one, jobs))
out.sort(key=lambda x: x[6])
with open("stations_event_day.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("centre net sta lat lon elev_m dist_km azimuth loc channel coverage_0230_0630 sps segments status".split()); w.writerows(out)
print("DONE", sum(1 for x in out if x[10] > 0), "of", len(out))
