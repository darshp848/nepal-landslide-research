"""Which acquisitions show the slope well enough to track? Correlation of the scar's windows with nearby clear same-orbit scenes."""
import csv, glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, track
from rasterio.features import rasterize
CROP = (slice(420, 780), slice(700, 1060))                 # 3.6 km box round the scar on the WIDE grid
T, sh = ol.grid(ol.WIDE, 10); scar = rasterize([ol.zones()["scar"]], sh, transform=T).astype(bool)
s20 = scar[::2, ::2]; j, i = np.where(scar[CROP]); q = (j % 7 == 0) & (i % 7 == 0); JS, IS = j[q], i[q]


def prep(f):
    nir, scl, t, id_ = track.load(f); v = scl[s20]
    return dict(f=os.path.basename(f), t=t, id=id_, cloud=float(np.load(f)["cloud"]), orbit=int(f[-7:-4]), nodata=float((nir[scar] == 0).mean()),
                scl_cloud=float(np.isin(v, (8, 9, 10)).mean()), scl_shadow=float((v == 3).mean()), hp=track.hp(nir[CROP]).astype("f2"), bright=float(np.median(nir[scar])))


if __name__ == "__main__":
    fs = sorted(glob.glob(f"{ol.DATA}/wide/*.npz"))
    with ProcessPoolExecutor(2) as ex: S = list(ex.map(prep, fs, chunksize=20))
    day = np.array([np.datetime64(s["t"][:10]).astype(int) for s in S]); orb = np.array([s["orbit"] for s in S]); nod = np.array([s["nodata"] > .05 for s in S])
    clear = np.array([s["scl_cloud"] <= .05 for s in S]) & ~nod; post = day >= np.datetime64("2026-08-26").astype(int)
    print(len(S), "scenes; no data", nod.sum(), "SCL-clear", clear.sum(), flush=True)
    out = []
    for k, s in enumerate(S):
        best = np.nan; ref = ""
        if not nod[k]:
            c = np.where(clear & (orb == orb[k]) & (post == post[k]) & (day != day[k]))[0]; d = abs(day[c] - day[k]); doy = np.minimum(d % 365, 365 - d % 365)
            c = np.unique(np.r_[c[np.argsort(d)[:4]], c[np.argsort(doy + d / 100)[:4]]])
            for r in c:
                v = float(np.median(track.shift(S[r]["hp"].astype("f4"), s["hp"].astype("f4"), JS, IS)[2]))
                if not v <= best: best, ref = v, S[r]["f"]
        out.append({**{a: s[a] for a in ("f", "t", "id", "orbit", "cloud", "nodata", "scl_cloud", "scl_shadow", "bright")}, "corr": best, "ref": ref, "usable": bool(best >= .5)})
        if k % 200 == 0: print(k, flush=True)
    with open(f"{ol.DATA}/usable.csv", "w", newline="") as fo: w = csv.DictWriter(fo, out[0].keys()); w.writeheader(); w.writerows(out)
    print("DONE", flush=True)
