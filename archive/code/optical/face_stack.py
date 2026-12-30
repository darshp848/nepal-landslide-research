"""Download the face window (NIR 10 m, SWIR and SCL 20 m) for every Sentinel-2 acquisition in the catalogue; save per-year npz."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from common import DATA, FACE, catalogue, orbit, read


def unique_rows():
    """One row per acquisition (date + satellite), newest baseline, skipping scenes that miss this corner of the tile."""
    best = {}
    for r in catalogue():
        k = (r["t"][:10], r["plat"])
        if k not in best or (r["baseline"] or "") > (best[k]["baseline"] or ""):
            best[k] = r
    return sorted(best.values(), key=lambda r: r["t"])


if __name__ == "__main__":
    rows = unique_rows()
    print(len(rows), "acquisitions")
    for y in [int(v) for v in sys.argv[1:]] or range(2017, 2027):
        f = f"{DATA}/face_{y}.npz"
        if os.path.exists(f):
            continue
        rr = [r for r in rows if r["t"].startswith(str(y))]
        jobs = [(r["href"][b], res) for r in rr for b, res in (("nir", 10), ("swir16", 20), ("scl", 20))]
        with ThreadPoolExecutor(12) as ex:
            a = list(ex.map(lambda q: read(q[0], FACE, q[1]), jobs))
        ok = [k for k in range(len(rr)) if all(v is not None for v in a[3 * k:3 * k + 3])]
        np.savez_compressed(f, id=[rr[k]["id"] for k in ok], t=[rr[k]["t"] for k in ok], orbit=[orbit(rr[k]) or 0 for k in ok],
                            cloud=[rr[k]["cloud"] for k in ok],
                            nir=np.stack([a[3 * k] for k in ok]).clip(0, 65535).astype("u2"),
                            swir=np.stack([a[3 * k + 1] for k in ok]).clip(0, 65535).astype("u2"),
                            scl=np.stack([a[3 * k + 2] for k in ok]).astype("u1"))
        print(y, len(rr), len(ok), os.path.getsize(f) // 1000000, "MB", flush=True)
