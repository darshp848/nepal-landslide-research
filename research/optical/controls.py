"""Choose 30 control glacier tongues near the source with a fixed rule, before any velocity is looked at.

A patch is 5x5 ITS_LIVE cells (600 m). Rule: glacier fraction 0.4-0.95 (so it holds a glacier edge), and elevation, slope, glacier
fraction and downhill position close to the target patch; at least 1.2 km apart; the 30 smallest standardised distances are kept.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import zarr
from common import DATA, dem_on
from scipy import ndimage as ndi

U = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
TARGET = (355650, 3130300)          # glacier front inside the scar
AREA = (340000, 3113000, 376000, 3143000)

g = zarr.open_group(U, mode="r")
x, y = g["x"][:], g["y"][:]
ice = (g["landice"][:] == 1).astype("f4")
B = (int(x[0] - 60), int(y[-1] - 60), int(x[-1] + 60), int(y[0] + 60))
dem = dem_on(B, 120)[:len(y), :len(x)]
assert dem.shape == ice.shape
gy, gx = np.gradient(dem, 120)
box = lambda a: ndi.uniform_filter(a.astype("f4"), 5, mode="nearest")
frac = box(ice)
elev = box(dem)
sx, sy = box(gx), box(gy)
slope = np.degrees(np.arctan(np.hypot(sx, sy)))
rough = np.sqrt(np.maximum(box(dem ** 2) - elev ** 2, 0))
drop = elev - ndi.minimum_filter(dem, 15)      # height above the lowest ground within ~900 m
j0, i0 = np.argmin(abs(y - TARGET[1])), np.argmin(abs(x - TARGET[0]))
F = {"elev": (elev, 300), "slope": (slope, 6), "frac": (frac, 0.2), "relief": (rough, 60), "drop": (drop, 200)}
print("target", {k: round(float(a[j0, i0]), 2) for k, (a, _) in F.items()}, "landice share of cells", ice[j0 - 2:j0 + 3, i0 - 2:i0 + 3].astype(int))
D = np.sqrt(sum(((a - a[j0, i0]) / s) ** 2 for a, s in F.values()))
X, Y = np.meshgrid(x, y)
ok = (frac >= 0.4) & (frac <= 0.95) & (X > AREA[0]) & (X < AREA[2]) & (Y > AREA[1]) & (Y < AREA[3]) & (np.hypot(X - TARGET[0], Y - TARGET[1]) > 1500)
ok[:, X[0] < 340000] = False
D = np.where(ok & (dem > 0), D, 99)
picks = []
while len(picks) < 30:
    j, i = np.unravel_index(np.argmin(D), D.shape)
    if D[j, i] > 6:
        break
    picks.append(dict(id=f"C{len(picks) + 1:02d}", x=float(x[i]), y=float(y[j]), j=int(j), i=int(i), dist=round(float(D[j, i]), 2),
                      **{k: round(float(a[j, i]), 2) for k, (a, _) in F.items()}))
    D[np.hypot(X - x[i], Y - y[j]) < 1200] = 99
tgt = dict(id="TARGET", x=float(x[i0]), y=float(y[j0]), j=int(j0), i=int(i0), dist=0.0, **{k: round(float(a[j0, i0]), 2) for k, (a, _) in F.items()})
json.dump([tgt] + picks, open(f"{DATA}/patches.json", "w"), indent=1)
for p in [tgt] + picks:
    print(p)
fig, ax = plt.subplots(figsize=(14, 11))
s = (slice(int((y[0] - AREA[3]) / 120), int((y[0] - AREA[1]) / 120)), slice(int((AREA[0] - x[0]) / 120), int((AREA[2] - x[0]) / 120)))
ax.pcolormesh(X[s] / 1e3, Y[s] / 1e3, ice[s], cmap="Blues", vmax=2)
ax.contour(X[s] / 1e3, Y[s] / 1e3, dem[s], levels=np.arange(3000, 7400, 400), colors="k", linewidths=0.3)
for p in [tgt] + picks:
    ax.plot(p["x"] / 1e3, p["y"] / 1e3, "r*" if p["id"] == "TARGET" else "ko", ms=9)
    ax.text(p["x"] / 1e3, p["y"] / 1e3, p["id"])
ax.set_aspect("equal")
plt.savefig(f"{DATA}/controls_map.png", dpi=60)
