"""Raspberry Shake data for the last hours before the collapse (20:30-02:30 UTC)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import concurrent.futures as cf
def f(s):
    t = time.time(); b, m = raw("AM", s, "00", "EHZ", "2026-08-25T20:30:00", "2026-08-26T02:30:00", c="RS", timeout=400, tries=3); print(s, len(b or b""), m, round(time.time() - t), flush=True)
with cf.ThreadPoolExecutor(2) as ex: list(ex.map(f, ["R2C6D", "RF015", "RE497", "RE2F2", "S8618", "R02C2", "R0F23"]))
print("DONE")
