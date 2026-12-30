"""Design pilot for R05 on the known Langtang scene only (used for tuning before, never part of the rate): the scar's own reading and 100 random outlines."""
import glob
import os

import numpy as np

import lib
import watch

T = {k: v for k, v in np.load(f"{lib.D}/terrain_098.npz").items()}
z0 = np.load(sorted(glob.glob(f"{lib.D}/goff/*.npz"))[0])
x, y = z0["x80"], z0["y80"]
X, Y = np.meshgrid(x, y)
cd = watch.downhill(T)
r, c = int(np.argmin(abs(y - lib.SY))), int(np.argmin(abs(x - lib.SX)))
sc = watch.outline(T, r, c)
print("scar outline", {k: round(v, 2) for k, v in sc.items()}, "template cells", int(watch.template(sc["aspect"])[0].sum()), "aspect used", watch.SCAR_ASPECT)
sc["aspect"] = watch.SCAR_ASPECT
near = np.hypot(X - lib.SX, Y - lib.SY) < 2500
S = watch.sample(T, 100, 1, near)
print("random outlines", len(S))
for f in sorted(glob.glob(f"{lib.D}/goff/*.npz")):
    z = np.load(f)
    L = [z[f"layer{i}_slantRangeOffset"] for i in (2, 3)]
    ok = watch.valid(L, T)
    for nm, k in (("no quality cut", ok), ("SNR >= 5 in both", ok & (z["layer2_snr"] >= 5) & (z["layer3_snr"] >= 5))):
        q = watch.read_offset(L, k, cd, sc)
        R = [watch.read_offset(L, k, cd, o) for o in S]
        d = np.array([w["down"] for w in R if "down" in w])
        print(os.path.basename(f)[4:21], f"{nm:17s} scar {q.get('down') if q.get('down') is None else round(q['down'], 1)} (share {q['share']:.2f}, ring {q['ring']:.2f}, c {q['c']}) | measured {len(d)}, "
              f"why not {dict(zip(*np.unique([w['why'] for w in R if w['why']], return_counts=True)))}, sd {1.4826 * np.median(abs(d - np.median(d))):.1f}, >=20: {(d >= 20).sum()} up {(d <= -20).sum()}, >=40: {(d >= 40).sum()} up {(d <= -40).sum()}, "
              f"5-95 % {np.percentile(d, 5):.0f} to {np.percentile(d, 95):.0f}")
