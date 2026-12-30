"""A1/A2 (added afterwards): stacked displacement towards each late-summer end scene, on a dense grid round the slope and for controls."""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, track
D = f"{ol.DATA}/wide/"; JG, IG = np.mgrid[440:790:5, 740:1020:5]; J, I = JG.ravel(), IG.ravel()


def one(x):
    import pairs
    fa, fb = D + x[0], D + x[1]; A, na, _ = pairs.hp(fa); B, nb, _ = pairs.hp(fb); st = pairs.LAB == "stable"
    e0, n0, c0 = track.shift(A, B, pairs.JS[st], pairs.IS[st]); k = (c0 >= .6) & (np.hypot(e0, n0) < 40)
    if k.sum() < 100: return None
    pe, _ = track.plane(pairs.E[st][k], pairs.N[st][k], e0[k]); pn, _ = track.plane(pairs.E[st][k], pairs.N[st][k], n0[k])
    G = np.c_[np.ones(len(J)), (I - pairs.IS.mean()) / 800., (J - pairs.JS.mean()) / 650.]; e, n, c = track.shift(A, B, J, I); bad = c < .6
    return np.where(bad, np.nan, e - G @ pe).astype("f4"), np.where(bad, np.nan, n - G @ pn).astype("f4")


if __name__ == "__main__":
    u = pd.read_csv(f"{ol.DATA}/usable.csv"); u["d"] = pd.to_datetime(u.t.str[:10]); u = u[u.usable & (u["corr"] >= .75) & (u.d != "2016-08-31") & (u.d < "2026-08-26")]
    doy = u.d.dt.dayofyear; R = {r["id"]: r for r in ol.unique_rows()}; u["gen"] = u.id.map(lambda i: float(R[i]["baseline"] or 0) >= 3); u = u[(doy >= 215) & (doy <= 268) & u.gen]
    P = [(a.f, b.f) for b in u.itertuples() for a in u.itertuples() if a.orbit == b.orbit and ((b.d - a.d).days >= 300 or (a.f, b.f) == ("2026-08-12_2c_119.npz", "2026-08-24_2a_119.npz"))]
    print(len(u), "scenes", len(P), "pairs", flush=True)
    with ProcessPoolExecutor(2) as ex: r = list(ex.map(one, P, chunksize=2))
    ok = [k for k, v in enumerate(r) if v is not None]
    np.savez_compressed(f"{ol.DATA}/dense.npz", a=[P[k][0] for k in ok], b=[P[k][1] for k in ok], e=np.stack([r[k][0] for k in ok]), n=np.stack([r[k][1] for k in ok]), J=JG, I=IG); print("DONE", flush=True)
