"""Design pilot of the second measure for R05, Langtang scene only."""
import numpy as np

import lib
import watch
import watch2

T = {k: v for k, v in np.load(f"{lib.D}/terrain_098.npz").items()}
cd = watch.downhill(T)
for d1, d2 in (("20260702", "20260714"), ("20260714", "20260726"), ("20260726", "20260819")):
    p = [q for q in lib.pairs("098") if q["d1"] == d1][-1]
    o = lib.load(p, wrapped=True)
    z1, z2 = (np.load(f"{lib.D}/gslcb40/098_{d}.npz") for d in (d1, d2))
    wr = np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4)).astype("c8")
    q = watch2.prepare(z1["HH"], z2["HH"], z1["x"], z1["y"], float(z1["fA"]), float(z1["fB"]), wr, o["coh20_u1"].astype("f4") / 250, o["x20"], o["y20"], T, o["x80"], o["y80"])
    X, Y = np.meshgrid(o["x80"], o["y80"])
    S = watch.sample(T, 100, 1, np.hypot(X - lib.SX, Y - lib.SY) < 2500)
    s = watch2.read_twoband(q, lib.SX, lib.SY, watch.SCAR_ASPECT)
    R = [(watch2.read_twoband(q, o["x80"][w["c"]], o["y80"][w["r"]], w["aspect"]), w) for w in S]
    v = []
    for a, w in R:
        m = watch.template(w["aspect"])[0]
        b = (slice(w["r"] - watch.H, w["r"] + watch.H + 1), slice(w["c"] - watch.H, w["c"] + watch.H + 1))
        c = np.median(cd[b][m & (T["lay"][b] + T["sha"][b] < 0.5)]) if w["vis"] > 0.1 else 0
        if a["v"] is not None and abs(c) >= 0.2:
            v.append(np.sign(c) * a["v"])
    v = np.array(v)
    print(d1, d2, "K", round(q["K"], 1), "scar", s, f"| ordinary measured {len(v)} of {len(S)}, sd {1.4826 * np.median(abs(v - np.median(v))):.1f}, >=20 {(v >= 20).sum()} up {(v <= -20).sum()}, >=40 {(v >= 40).sum()} up {(v <= -40).sum()}, "
          f"largest {np.abs(v).max():.0f}; why not {dict(zip(*np.unique([a['why'] for a, _ in R], return_counts=True)))}")
