"""Check HyP3 against our own burst interferograms away from the source (> 5 km): sign, agreement, noise, and loop closure.
Uses the 20 m HyP3 crop (E 347360-363360, N 3122000-3138000) and our 40 m ifg (E 349000-362000, N 3124000-3136000)."""
import numpy as np

import rule
from s1 import D

for f in sorted((D / "ifg").glob("*.npz")):
    z, h = np.load(f), np.load(D / "hyp" / f.name)
    c = z["c"]
    w = h["wr20"] / 1e4
    p = np.where(h["coh20"] > 0, np.exp(1j * w), 0)
    # HyP3 20 m -> 40 m cells on our grid: our cell (r, q) spans x = 349000+40q, y = 3136000-40r
    r0, q0 = (3138000 - 3136000) // 20, (349000 - 347360) // 20
    n, m = c.shape
    s = p[r0:r0 + 2 * n, q0:q0 + 2 * m].reshape(n, 2, m, 2).mean((1, 3))
    hc = (h["coh20"] / 250.0)[r0:r0 + 2 * n, q0:q0 + 2 * m].reshape(n, 2, m, 2).mean((1, 3))
    y, x = np.mgrid[0:n, 0:m]
    d = np.hypot(349020 + 40 * x - rule.SRC[0], 3135980 - 40 * y - rule.SRC[1])
    ok = (d > 5000) & (np.abs(c) > .6) & (np.abs(s) > .8)
    for nm, q in (("same sign", s * np.conj(c)), ("opposite", s * c)):
        u = q[ok] / np.abs(q[ok])
        # take out a plane by maximising over small ramps
        best = max(abs(np.mean(u * np.exp(1j * (a * x[ok] + b * y[ok])))) for a in np.linspace(-.04, .04, 33) for b in np.linspace(-.04, .04, 33))
        print(f.stem, nm, "n", ok.sum(), f"mean resultant after plane {best:.2f}")
    print("   our |coh| vs HyP3 coh, far cells: corr", np.round(np.corrcoef(np.abs(c)[d > 5000], hc[d > 5000])[0, 1], 2),
          "medians", np.round(np.median(np.abs(c)[d > 5000]), 2), np.round(np.median(hc[d > 5000]), 2))

# closure of unwrapped sums at 80 m, far cells: 24-day pair minus the two 12-day pairs
T = rule.terrain()
for a, b, c in (("20260707", "20260719", "20260731"), ("20260719", "20260731", "20260812"), ("20260731", "20260812", "20260824")):
    q = []
    for x, y in ((a, b), (b, c), (a, c)):
        z = np.load(D / "hyp" / f"T019_{x}_{y}.npz")
        q.append((z["re"].astype("f8") + 1j * z["im"], z["coh"].astype("f8")))
    cl = np.angle(q[0][0] * q[1][0] * np.conj(q[2][0]))
    ok = (T["dist"] > 5000) & (np.min([k[1] for k in q], 0) > .5)
    md = np.angle(np.mean(np.exp(1j * cl[ok])))
    r = np.angle(np.exp(1j * (cl[ok] - md)))
    print("closure", a, b, c, f"median offset {md:+.2f} rad, robust sd {1.4826 * np.median(np.abs(r)):.2f} rad = {1.4826 * np.median(np.abs(r)) * rule.LAM / 4 / np.pi * 10:.1f} mm, n {ok.sum()}")
