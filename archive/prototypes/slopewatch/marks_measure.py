"""Pass marks M1 to M3 on made-up files. Definitions: PASSMARKS.md.

python marks_measure.py dev      development seeds, a fifth of the trials, prints only
python marks_measure.py final    seeds from 1,000,000, writes results/measure_marks.json"""
import json
import math
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from slopewatch import config, goff, madeup, measure

S = config.load().measure
OUT = Path(__file__).parent / "results"
# name, trials, shift in the range direction, shift along track, noise factor (None: drawn from 0.5 to 1.5), extra noise inside the area, smear in metres (layer 2), width the file states
RUNS = [("M1 50 cm range", 500, 50, 0, None, 1, 240, 240), ("M2 50 cm along track", 500, 0, 50, None, 1, 240, 240), ("M3 nothing moved", 1000, 0, 0, None, 1, 240, 240),
        ("20 cm range", 300, 20, 0, None, 1, 240, 240), ("30 cm range", 300, 30, 0, None, 1, 240, 240),
        ("50 cm range, noise x2", 300, 50, 0, 2, 1, 240, 240), ("nothing moved, noise x2", 300, 0, 0, 2, 1, 240, 240),
        ("50 cm range, area three times noisier", 300, 50, 0, None, 3, 240, 240), ("nothing moved, area three times noisier", 300, 0, 0, None, 3, 240, 240),
        ("50 cm range, window 400 m and stated so", 300, 50, 0, None, 1, 400, 400),
        ("50 cm range, window 400 m but file states 240 m", 300, 50, 0, None, 1, 400, 240)]


def trial(job):
    seed, rng_cm, along_cm, noise, inside, smear, stated = job
    noise = noise or float(np.random.default_rng(seed + 10 ** 9).uniform(0.5, 1.5))
    s = madeup.scene(seed, noise=noise, shift_range_cm=rng_cm, shift_along_cm=along_cm, noise_inside=inside, smear_m=smear, stated_m=stated, direction="Ascending" if seed % 2 else "Descending")
    with tempfile.TemporaryDirectory() as d:
        madeup.write(f"{d}/a.h5", s)
        try:
            r = measure.measure_file(f"{d}/a.h5", config.Area("t", "t", s.outline), S)
        except goff.NotUsable as e:
            return dict(refused=str(e), c={})
    return dict(refused=r.refused, c={k: (v.value_cm, v.error_cm, v.moved) for k, v in r.components.items()})


def interval(k, n):
    """95 % Wilson interval in per cent."""
    p, z = k / n, 1.96
    m, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * (m + s * h) / (1 + z * z / n), 1) for s in (-1, 1)]


def main(final):
    res = {}
    with ProcessPoolExecutor() as ex:
        for i, (name, n, a, b, noise, inside, smear, stated) in enumerate(RUNS):
            n = n if final else n // 5
            base = (1_000_000 if final else 0) + 10_000 * i
            t = list(ex.map(trial, [(base + j, a, b, noise, inside, smear, stated) for j in range(n)], chunksize=8))
            comp, true = ("range", a) if a else ("along_track", b)
            r = dict(trials=n, first_seed=base)
            got = [q["c"][comp] for q in t if comp in q["c"]]
            r["measured"] = len(got)
            r["median_error_cm"] = round(float(np.median([g[1] for g in got])), 1) if got else None
            r["true_value_within_error"] = sum(abs(g[0] - true) <= g[1] for g in got)
            if true:
                k = sum(g[2] and abs(g[0] - true) <= g[1] for g in got)
                r["flagged"] = sum(g[2] for g in got)
                r["found"], r["found_percent"] = k, round(100 * k / n, 1)
                r["median_reading_cm"] = round(float(np.median([g[0] for g in got])), 1) if got else None
            else:
                k = sum(any(g[2] for g in q["c"].values()) for q in t)
                r["files_flagged"], r["files_flagged_percent"] = k, round(100 * k / n, 1)
                r["measured_in_both_directions"] = sum(len(q["c"]) == 2 for q in t)
            r["interval_95_percent"] = interval(k, n)
            if name[:2] in ("M1", "M2"):
                r["passed"] = k / n >= 0.90
            if name[:2] == "M3":
                r["passed"] = k / n <= 0.05
            res[name] = r
            print(name, json.dumps(r), flush=True)
    if final:
        OUT.mkdir(exist_ok=True)
        (OUT / "measure_marks.json").write_text(json.dumps(dict(settings=S, runs=res), indent=1) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] not in (["dev"], ["final"]):
        sys.exit(__doc__)
    main(sys.argv[1] == "final")
