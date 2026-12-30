"""Pack Green's functions fetched from the EarthScope Syngine service into valleyalarm/data/greens.npz.

Run `fetch` once with network access, then `pack`. The packed file ships with the package, so nobody needs to
repeat this. Model ak135f_2s (regional) and ak135f_5s (distant). Vertical ground velocity, 1 sample per second.
Credit: Syngine, Krischer et al. 2017, doi:10.1785/0220160210; Instaseis, van Driel et al. 2015, doi:10.5194/se-6-701-2015.

Conventions, checked against static solutions (tests/test_sources.py):
  forces  response to an impulse of 1e12 N s at the surface: up (Fz) and towards the receiver (Fh)
  moments response to a step of 1e16 N m; frame r up, t south, p towards the receiver
"""
import pathlib
import sys

import numpy as np

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
d = {}
for f in sorted(src.glob("near_*.npz")):
    z = np.load(f)
    d[f.stem] = z["v"][:, :700].astype("f4")
    d["near_deg"] = z["deg"].astype("f4")
for f in sorted(src.glob("tele*.npz")):
    z = np.load(f)
    v = z["v"][::2, :3500]                                  # every 0.5 degree
    v = v[:, :3500].reshape(v.shape[0], -1, 2).mean(2)      # 2 s samples are enough below 0.1 Hz
    s = np.abs(v).max() / 32000
    d[f.stem], d[f.stem + "_scale"] = np.round(v / s).astype("i2"), np.float64(s)
    d["tele_off_deg"] = (z["deg"][::2] - z["deg"][0]).astype("f4")
d["t0"] = np.float64(-20.0)
np.savez_compressed(out, **d)
print(out, out.stat().st_size // 1024, "KiB")
