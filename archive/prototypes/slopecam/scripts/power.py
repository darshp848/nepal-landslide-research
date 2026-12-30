"""Run time measured here, then turned into an estimate for a small board computer (Raspberry Pi Zero 2 W). Nothing was run on a board."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import cv2
import numpy as np
from slopecam.sim import fractal
from slopecam.station import layout
from slopecam.tracker import Files, Tracker

cv2.setNumThreads(1)
c = json.load(open(os.path.join(os.path.dirname(__file__), "..", "example_site.json")))
r = np.random.default_rng(0)
im = np.clip(cv2.GaussianBlur(fractal(r, 3040, 4056, 1.0), (0, 0), .9) * 30 + 120 + r.normal(0, 2, (3040, 4056)), 0, 255).astype(np.uint8)
b = cv2.imencode(".jpg", im, [1, 92])[1]
cpu = time.process_time
t = cpu(); [cv2.imdecode(b, 0) for _ in range(8)]; dec = cpu() - t
tr = Tracker(layout(c)); p = Files([im] * 8)
for d in range(6):
    t = cpu(); tr.step(p, 24 * d + 12, 5); st = cpu() - t
print(f"measured here, one core: reading 8 pictures of 12 Mpx {dec:.2f} s, measuring {len(tr.L.xy)} patches against 4 references {st:.2f} s")
print(f"one reference on the card: {sum(tr.bank[-1][k].nbytes for k in 'PT') / 1e6:.1f} MB")
for name, slow, boot, cam, modem in (("likely", 12, 40, 30, 60), ("bad case", 40, 90, 90, 300)):
    run = (dec + st) * slow
    # W: boot 1.2 (guess), camera on 0.6 + 0.73 (reported), one busy core 1.1 (reported: 220 mA at 5 V), modem 1.0 (guess)
    J = boot * 1.2 + cam * 1.33 + run * 1.1 + 10 * 1.0 + modem * 1.0
    sleep = 0.0025 + 0.005
    print(f"{name}: board {slow} times slower (guess): {run:.0f} s of computing, awake {boot + cam + run + 10:.0f} s an hour, {J:.0f} J an hour; "
          f"average in daylight {J / 3600 + sleep:.3f} W, over 24 h with 11 bursts {J * 11 / 86400 + sleep:.3f} W")
