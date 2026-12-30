"""Main session's separate check of the coherence-loss claim. Uses the HyP3 grids but none of the track's own statistics.

Each place is compared with ITSELF: drop = median coherence of its other 12-day July-August pairs (all years) minus coherence in this pair.
The source's rock drop is ranked against every shifted copy of the source outline on similar, visible, ice-free ground.
"""
import pathlib
import re

import numpy as np

R = pathlib.Path("./data/s1slc")
T = dict(np.load(R / "terrain80.npz"))
src = T["src"] >= .5
rr, cc = np.where(src)
r0, c0, h = int(rr.mean().round()), int(cc.mean().round()), 14
M = src[r0 - h:r0 + h + 1, c0 - h:c0 + h + 1]
rng = np.random.default_rng(1)

for tr in ("019", "121"):
    pairs = {}
    for f in sorted((R / "hyp").glob(f"T{tr}_*.npz")):
        a, b = re.findall(r"\d{8}", f.name)
        d = (np.datetime64(f"{b[:4]}-{b[4:6]}-{b[6:]}") - np.datetime64(f"{a[:4]}-{a[4:6]}-{a[6:]}")).astype(int)
        if d == 12 and "0701" <= a[4:] and b[4:] <= "0831" and not (a <= "20260826" < b):
            pairs[a, b] = np.load(f)["coh"].astype("f4")
    ok = (T[f"vis{tr[1:] if tr[0] == '0' else tr}"] >= .5) & (T["rgi"] < .5)
    S = np.stack([np.where(ok, x, np.nan) for x in pairs.values()])
    asp = np.radians(T["asp"])

    def cells(i, j):
        return (slice(i - h, i + h + 1), slice(j - h, j + h + 1))

    def info(i, j):
        w = cells(i, j)
        m = M & ok[w]
        if m.sum() < 15:
            return None
        return m, T["slope"][w][m].mean(), T["h"][w][m].mean(), np.degrees(np.arctan2(np.sin(asp[w][m]).mean(), np.cos(asp[w][m]).mean()))

    s0 = info(r0, c0)
    pts = []
    for i in range(h + 1, 450 - h - 1, 5):
        for j in range(h + 1, 750 - h - 1, 5):
            if np.hypot(i - r0, j - c0) < 25:
                continue
            q = info(i, j)
            if q and abs(q[1] - s0[1]) <= 8 and abs(q[2] - s0[2]) <= 500:
                pts.append((i, j, q[0], abs((q[3] - s0[3] + 180) % 360 - 180) <= 45))
    val = lambda i, j, m: np.array([np.nanmean(p[cells(i, j)][m]) if np.isfinite(p[cells(i, j)][m]).sum() >= 10 else np.nan for p in S])
    v0, V = val(r0, c0, s0[0]), np.array([val(i, j, m) for i, j, m, _ in pts])
    same = np.array([p[3] for p in pts])
    print(f"\ntrack {tr}: {len(pairs)} pairs, {s0[0].sum()} source rock cells, {len(pts)} similar places ({same.sum()} facing the same way)")
    big = []
    for k in range(len(pairs)):
        o = [n for n in range(len(pairs)) if n != k]
        big.append(np.nanmedian(V[:, o], axis=1) - V[:, k])
    big = np.array(big)
    P = np.array([(p[0], p[1]) for p in pts])
    for thr in (.3, .4):
        tot = []
        for k in range(len(pairs)):
            todo, n = P[big[k] >= thr].tolist(), 0
            while todo:  # merge places closer than one outline width into one alarm
                q = todo.pop()
                todo = [x for x in todo if np.hypot(x[0] - q[0], x[1] - q[1]) > 2 * h]
                n += 1
            tot.append(n)
        print(f"  drop of {thr} or more elsewhere: {np.sum(big >= thr)} of {np.isfinite(big).sum()} place-pairs; separate places per pair: {tot}")
    for k, (a, b) in enumerate(pairs):
        o = [n for n in range(len(pairs)) if n != k]
        d0, D = np.nanmedian(v0[o]) - v0[k], np.nanmedian(V[:, o], axis=1) - V[:, k]
        g, gs = np.isfinite(D), np.isfinite(D) & same
        print(f"  {a}-{b[4:]}  source coh {v0[k]:.2f}  drop {d0:+.2f}  typical drop {np.nanmedian(D):+.2f}  places with a drop as big: "
              f"{np.sum(D[g] >= d0)}/{g.sum()}, same facing {np.sum(D[gs] >= d0)}/{gs.sum()}")
