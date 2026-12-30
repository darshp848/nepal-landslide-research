"""Download day files from an open archive into an SDS tree that the replay reads.

usage: python scripts/fetch_archive.py FOLDER 2026-05-01 2026-06-01 NK.KKN.--.BHZ IO.EVN.--.BHZ
Read-only requests to the EarthScope archive, four at a time; no account, no personal details.
"""
import collections
import pathlib
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

URL = "https://service.earthscope.org/fdsnws/dataselect/1/query?net={}&sta={}&loc={}&cha={}&start={}T00:00:00&end={}T00:00:00"


def fetch(job):
    root, day, (n, s, loc, c) = job
    code = "" if loc == "--" else loc
    p = root / str(day.year) / n / s / f"{c}.D" / f"{n}.{s}.{code}.{c}.D.{day.year}.{day.timetuple().tm_yday:03d}"
    if p.exists():
        return "have"
    p.parent.mkdir(parents=True, exist_ok=True)
    for k in range(5):
        try:
            with urllib.request.urlopen(URL.format(n, s, loc, c, day, day + timedelta(days=1)), timeout=120) as r:
                b = r.read() if r.status == 200 else b""
            p.write_bytes(b)
            return "ok" if b else "empty"
        except OSError:
            time.sleep(3 * 2 ** k)
    print("failed", day, s, flush=True)
    return "failed"


def main():
    root, t0, t1 = pathlib.Path(sys.argv[1]), date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3])
    jobs = [(root, t0 + timedelta(days=i), tuple(c.split("."))) for i in range((t1 - t0).days) for c in sys.argv[4:]]
    with ThreadPoolExecutor(4) as ex:
        print(dict(collections.Counter(ex.map(fetch, jobs))))


if __name__ == "__main__":
    main()
