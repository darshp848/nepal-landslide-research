"""NIR (10 m) and scene class (20 m) on the 16 x 13 km window for every acquisition. One npz per scene; restartable."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
D = f"{ol.DATA}/wide"; os.makedirs(D, exist_ok=True)
rows = ol.unique_rows(); t0 = time.time(); print(len(rows), "acquisitions", flush=True)
rows = sorted(rows, key=lambda r: r["t"][:4] not in ("2026", "2025"))
def one(r):
    f = f"{D}/{r['t'][:10]}_{r['plat'][-2:]}_{ol.orbit(r):03d}.npz"
    if os.path.exists(f): return 1
    n = ol.read(r["href"]["nir"], ol.WIDE, 10)
    s = ol.read(r["href"]["scl"], ol.WIDE, 20)
    if n is None or s is None: return 0
    np.savez_compressed(f + ".tmp.npz", nir=n.astype("u2"), scl=s.astype("u1"), id=r["id"], t=r["t"], cloud=r["cloud"] or -1)
    os.rename(f + ".tmp.npz", f); return 1
done = 0
for i in range(0, len(rows), 60):
    done += sum(ol.pmap(one, rows[i:i + 60])); print(done, "of", i + 60, f"{time.time() - t0:.0f} s", flush=True)
print("DONE", flush=True)
