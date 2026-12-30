"""Fetch 02:30-06:30 UTC 26 Aug 2026 vertical data for each listed station; report what exists."""
import csv, os, io, time, concurrent.futures as cf
import fd
from obspy import read
D = fd.D
os.makedirs(D + "event", exist_ok=True)
rows = list(csv.DictReader(open(D + "stations_listed.csv", encoding="utf8")))
seen, jobs = set(), []
for r in rows:
    if r["net"] == "SY" or (r["net"], r["sta"]) in seen:
        continue
    seen.add((r["net"], r["sta"]))
    for b in ("HH", "BH", "EH", "SH", "HN"):
        c = [x for x in r["channels"].split() if x.split(".")[1].startswith(b)]
        if c:
            jobs.append((r, sorted({x.split(".")[0] for x in c})[0], b))
            break


def one(j):
    r, loc, b = j
    fn = f"{D}event/{r['net']}.{r['sta']}.mseed"
    t = time.time()
    if not os.path.exists(fn):
        raw, m = fd.get(r["net"], r["sta"], loc, b + "Z", "2026-08-26T02:30:00", "2026-08-26T06:30:00", timeout=40, tries=2)
        if raw:
            open(fn, "wb").write(raw)
        else:
            return r, loc, b, 0, 0, m, time.time() - t
    z = read(fn).select(component="Z")
    return r, loc, b, round(sum(x.stats.npts * x.stats.delta for x in z) / 14400, 2), z[0].stats.sampling_rate, "ok", time.time() - t


out = []
ex = cf.ThreadPoolExecutor(10)
for f in cf.as_completed([ex.submit(one, j) for j in jobs]):
    r, loc, b, cov, sr, m, dt = f.result()
    out.append([r["net"], r["sta"], r["lat"], r["lon"], r["dist_km"], r["az"], loc, b + "Z", cov, sr, m])
    print(*out[-1], round(dt, 1), flush=True)
out.sort(key=lambda x: float(x[4]))
with open(D + "stations_recorded.csv", "w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow("net sta lat lon dist_km az loc band coverage sps note".split())
    w.writerows(out)
print("with data", sum(1 for x in out if x[8] > 0), "of", len(out))
