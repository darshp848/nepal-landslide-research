"""Close-up of the source on chosen dates. argv: output, dates, x0,y0,x1,y1, top reflectance, columns."""
import sys
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import DATA, catalogue, dem_on, orbit, read, rgb

out, dates = sys.argv[1], sys.argv[2].split(",")
b = tuple(int(v) for v in sys.argv[3].split(","))
tops = [float(v) for v in sys.argv[4].split(",")]
nc = int(sys.argv[5])
rows = catalogue()
pick = [next(r for r in sorted(rows, key=lambda r: r["cloud"]) if r["t"].startswith(d) and (r["nodata"] or 0) < 60) for d in dates]
with ThreadPoolExecutor(10) as ex:
    im = list(ex.map(lambda a: read(a[0]["href"][a[1]], b), [(r, c) for r in pick for c in ("red", "green", "blue")]))
dem = dem_on(b)
nr = -(-len(pick) // nc)
asp = (b[3] - b[1]) / (b[2] - b[0])
fig, ax = plt.subplots(nr, nc, figsize=(11 * nc, 11 * asp * nr + 0.5 * nr), squeeze=False)
ext = [b[0] / 1e3, b[2] / 1e3, b[1] / 1e3, b[3] / 1e3]
for k, (a, r) in enumerate(zip(ax.flat, pick)):
    a.imshow(rgb(*im[3 * k:3 * k + 3], top=tops[k % len(tops)]), extent=ext, interpolation="bicubic")
    c = a.contour(dem, levels=np.arange(3600, 6800, 100), extent=ext, origin="upper", colors="yellow", linewidths=0.4)
    a.clabel(c, fontsize=7)
    a.set_title(f"{r['id']} R{orbit(r)} {r['t'][11:16]}", fontsize=11)
    a.set_xticks(np.arange(np.ceil(ext[0] * 10) / 10, ext[1], 0.2))
    a.set_yticks(np.arange(np.ceil(ext[2] * 10) / 10, ext[3], 0.2))
    a.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(f"{DATA}/{out}.png", dpi=62)
