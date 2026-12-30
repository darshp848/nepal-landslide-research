"""Print a catalogue summary, then a big-panel look at the face on chosen dates (argv: output name, then dates)."""
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import DATA, FACE, FIG, catalogue, dem_on, orbit, read, rgb

rows = catalogue()
out, dates = sys.argv[1], sys.argv[2].split(",")
top = float(sys.argv[3]) if len(sys.argv) > 3 else 6000
if out == "summary":
    print(len(rows), rows[0]["t"], rows[-1]["t"], Counter((r["t"][:4], orbit(r)) for r in rows))
    print(Counter((r["baseline"], r["off"]) for r in rows))
    sys.exit()
pick = [next(r for r in sorted(rows, key=lambda r: r["cloud"]) if r["t"].startswith(d)) for d in dates]
with ThreadPoolExecutor(10) as ex:
    im = list(ex.map(lambda a: read(a[0]["href"][a[1]], FACE), [(r, b) for r in pick for b in ("red", "green", "blue")]))
dem = dem_on(FACE)
n = len(pick)
nc = min(2, n) if n < 5 else 3
nr = -(-n // nc)
fig, ax = plt.subplots(nr, nc, figsize=(10.5 * nc, 7.3 * nr), squeeze=False)
ext = [FACE[0] / 1e3, FACE[2] / 1e3, FACE[1] / 1e3, FACE[3] / 1e3]
for k, (a, r) in enumerate(zip(ax.flat, pick)):
    a.imshow(rgb(*im[3 * k:3 * k + 3], top=top), extent=ext, interpolation="nearest")
    a.contour(dem, levels=np.arange(3600, 6800, 200), extent=ext, origin="upper", colors="yellow", linewidths=0.4)
    a.set_title(f"{r['id']} R{orbit(r)} tile cloud {r['cloud']:.0f}% sun {r['sunel']:.0f} deg", fontsize=11)
    a.set_xticks(np.arange(353, 356.9, 0.5))
    a.grid(alpha=0.2)
plt.tight_layout()
plt.savefig(f"{DATA}/{out}.png", dpi=62)
