"""Fetch single bursts one at a time, keep an int16 crop around the source, delete the raw file.
Usage: 06_bursts.py track date [date...]"""
import json
import sys

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.windows import Window

import edl
from s1 import D, Geo, bursts, height, parse

BOX = (346500, 364500, 3122000, 3139000)  # UTM 45N crop, about 9 km either side of the source
to_ecef = Transformer.from_crs(32645, 4978, always_xy=True)


def run(track, date):
    out = D / "crops" / f"T{track:03d}_{date}.npy"
    if out.exists():
        return print("have", out.name)
    out.parent.mkdir(exist_ok=True)
    b = bursts(track)[date]
    x = edl.fetch(b["xml"], D / f"tmp_{track}_{date}.xml")
    m = parse(x, b["sw"], b["t"])
    m["sat"], m["date"] = b["sat"], date
    g = Geo(m)
    X, Y = np.meshgrid(np.arange(BOX[0], BOX[1], 100.0), np.arange(BOX[2], BOX[3], 100.0))
    H = height(X.ravel(), Y.ravel()).reshape(X.shape)
    l, s, _ = g.rdr(np.stack(to_ecef.transform(X, Y, H), -1))
    l0, l1 = max(0, int(l.min()) - 10), min(m["lines"], int(l.max()) + 10)
    s0, s1 = max(0, int(s.min()) - 40), min(m["samples"], int(s.max()) + 40)
    t = edl.fetch(b["url"], D / f"tmp_{track}_{date}.tiff", budget=100)
    if t is None:
        return print(track, date, "partial, will resume")
    with rasterio.open(t) as ds:
        assert (ds.height, ds.width) == (m["lines"], m["samples"]), (ds.shape, m["lines"], m["samples"])
        a = ds.read(1, window=Window(s0, l0, s1 - s0, l1 - l0))
    iq = np.stack([a.real, a.imag], -1).astype("i2")
    m.update(l0=l0, s0=s0)
    tmp = out.with_suffix(".part.npy")
    np.save(tmp, iq)
    json.dump(m, open(out.with_suffix(".json"), "w"))
    tmp.replace(out)
    t.unlink()
    x.unlink()
    print(out.name, iq.shape, f"{iq.nbytes / 1e6:.0f} MB", b["sat"], "burst", m["burst_no"], "valid lines", m["burst"]["l0"], m["burst"]["l1"],
          "mean amp", round(float(np.hypot(*iq.astype("f4").reshape(-1, 2).T).mean()), 1), flush=True)


# "next" does the first unfinished entry only, so the machine-wide job slot is handed back after each date.
QUEUE = [(19, d) for d in "20260707 20260719 20260731 20260625 20260618".split()] + [(121, d) for d in "20260702 20260819".split()] + \
        [(121, "20260807")] + [(19, d) for d in "20250810 20250822 20180811 20180823 20180706 20180718 20250705 20250717 20240803 20240815".split()] + \
        [(121, d) for d in "20260714 20260726".split()]  # reordered 20:02 on 23 Dec: 12-day pairs in other summers first

if __name__ == "__main__":
    if sys.argv[1] == "next":
        left = [(t, d) for t, d in QUEUE if not (D / "crops" / f"T{t:03d}_{d}.npy").exists()]
        print(len(left), "dates left before this run")
        if left:
            run(*left[0])
    else:
        for d in sys.argv[2:]:
            run(int(sys.argv[1]), d)
