"""Smoke test for sim.py: analytic self-test plus a 60+60 slope run of the base scenario. Under 10 s.
    python smoke_test.py            (exit code 0 = pass)
"""
import os
import subprocess
import sys
import tempfile
import time

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(tempfile.gettempdir(), "forecast_sim_smoke")
t0 = time.time()
r = subprocess.run([sys.executable, os.path.join(here, "sim.py"), "--prior", os.path.join(here, "prior.json"),
                    "--out", out, "--smoke"], capture_output=True, text=True)
print(r.stdout[-1500:])
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
lines = open(os.path.join(out, "summary.csv")).read().strip().splitlines()
assert len(lines) > 10, "summary.csv too short"
assert "selftest ok" in r.stdout
print("PASS in %.1f s, %d summary rows, output in %s" % (time.time() - t0, len(lines) - 1, out))
