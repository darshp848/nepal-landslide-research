"""C: how old is the newest open sample? Replaces latency_check.csv, which an unfinished background job had overwritten with NameError rows.
Every station that recorded on 26 Aug 2026 is probed (three rounds for the IRIS stations). Age = now minus the last sample returned."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import common
from common import *
import csv, concurrent.futures as cf
SE = [r for r in csv.DictReader(open("../stations_event_day.csv")) if float(r["coverage_0230_0630"]) > .05]
SE += [r for r in csv.DictReader(open("../stations_event_day.csv")) if (r["net"], r["sta"]) in (("IC", "LSA"), ("21", "UT60"), ("K5", "WANG"), ("AM", "R9445"))]
STEP = [600, 3600, 3 * 3600, 6 * 3600, 12 * 3600, 86400, 2 * 86400, 3 * 86400, 5 * 86400, 7 * 86400, 14 * 86400, 21 * 86400, 30 * 86400, 60 * 86400]
def newest(n, s, loc, cha, c, w0, w1):
    """time of the newest sample in a window, None if empty; raises after three failed tries"""
    for k in range(3):
        try:
            with common._sem[c]: x = common.S.get(BASE[c] + "dataselect/1/query", params=dict(net=n, sta=s, loc=loc, cha=cha, start=w0.isoformat()[:19], end=w1.isoformat()[:19], nodata="204"), timeout=90)
            if x.status_code in (200, 204, 404): return max(q.stats.endtime for q in read(io.BytesIO(x.content))) if x.status_code == 200 and len(x.content) > 128 else None
            e = f"HTTP {x.status_code}"
        except Exception as z: e = type(z).__name__
        time.sleep(3)
    raise RuntimeError(e)
def probe(r):
    n, s = r["net"], r["sta"]; c = "RS" if n == "AM" else "IRIS"; loc = r["loc"] or "--"; last = 0; note = ""
    if n in ("NQ",): loc = "01"
    if n == "AM" or n == "IC" or n == "21": loc = "00"
    t = T()
    try:
        lo, hit = 0, None                                                    # lo: youngest age already found empty
        for a in STEP:
            q = newest(n, s, loc, r["channel"], c, t - a, t - a + min(600, a))
            if q: hit = q; break
            lo = a
        if hit is None: return r, "", "nothing in any probe back to 60 days", t
        hi = t - hit
        if STEP.index(a) == 0: return r, max(round(t - hit), 0), "measured", t
        while hi - lo > max(300, .1 * hi):                                    # narrow down between the empty and the filled probe
            m = (hi + lo) / 2; q = newest(n, s, loc, r["channel"], c, t - m, t - m + 600)
            if q: hi = t - q
            else: lo = m
        return r, round(hi), f"newest sample found; a probe at {lo:.0f} s was empty", t
    except RuntimeError as e: return r, "", f"no answer from the data centre ({e})", t
rows = []
for rd in (1, 2, 3):
    J = [r for r in SE if rd == 1 or r["net"] != "AM"]
    with cf.ThreadPoolExecutor(5) as ex:
        for r, age, m, t in ex.map(probe, J):
            rows.append([rd, t.isoformat()[:19], r["net"], r["sta"], r["dist_km"], r["channel"], age, m]); print(*rows[-1], flush=True)
    with open("../latency_check.csv", "w", newline="") as f: w = csv.writer(f); w.writerow("round checked_utc net sta dist_km channel newest_sample_age_s how".split()); w.writerows(rows)
    if rd < 3: time.sleep(600)
print("DONE")
