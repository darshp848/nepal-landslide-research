"""Colour and short-wave chips of the face: Sentinel-2 (usable scenes, June-November, and after the event) and Landsat C2 L2 1987-2026."""
import os, sys, time
import numpy as np, pandas as pd, rasterio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from rasterio.warp import Resampling, reproject
import planetary_computer as pc
f = f"{ol.DATA}/s2_face.npz"
if not os.path.exists(f):
    u = pd.read_csv(f"{ol.DATA}/usable.csv"); u = u[(u.nodata < .05) & (u["corr"] >= .6) & (u.scl_cloud < .5) & u.t.str[5:7].isin(["06", "07", "08", "09", "10", "11"])]; R = {r["id"]: r for r in ol.unique_rows()}
    print("S2", len(u), flush=True); rows = [R[i] for i in u.id]; t0 = time.time()
    a = ol.pmap(lambda q: ol.read(R[q[0]]["href"][q[1]], ol.FACE, 10 if q[1] != "swir16" else 20), [(r["id"], b) for r in rows for b in ("red", "green", "blue", "nir", "swir16")])
    ok = [k for k in range(len(rows)) if all(v is not None for v in a[5 * k:5 * k + 5])]
    np.savez_compressed(f, id=[rows[k]["id"] for k in ok], t=[rows[k]["t"] for k in ok], orbit=[ol.orbit(rows[k]) for k in ok], vis=np.stack([np.stack(a[5 * k:5 * k + 4]) for k in ok]).astype("u2"), swir=np.stack([a[5 * k + 4] for k in ok]).astype("u2"))
    print("S2 saved", len(ok), round(time.time() - t0), "s", flush=True)
f = f"{ol.DATA}/landsat_face.npz"; T, sh = ol.grid(ol.FACE, 30); BA = ("blue", "green", "red", "nir08", "swir16", "qa_pixel")
def chip(x):
    out = []
    for b in BA:
        for k in range(4):
            try:
                with rasterio.Env(**ol.ENV), rasterio.open(pc.sign_url(x["assets"][b]["href"])) as d:
                    o = np.zeros(sh, "u2"); reproject(rasterio.band(d, 1), o, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.nearest); out.append(o); break
            except KeyError: return None
            except Exception as e: err = str(e)[:80]; time.sleep(2 * 2 ** k)
        else: print("fail", x["id"], err, flush=True); return None
    return np.stack(out)
if not os.path.exists(f):
    X = [x for y in range(1987, 2027) for x in ol.pc_search("landsat-c2-l2", f"{y}-06-01", f"{y}-12-10", {"eo:cloud_cover": {"lt": 60}})]
    X = [x for x in X if not (x["properties"]["platform"] == "landsat-7" and x["properties"]["datetime"] > "2003-06") and "nir08" in x["assets"]]; print("Landsat", len(X), flush=True)
    C = []
    for k in range(0, len(X), 60): C += ol.pmap(chip, X[k:k + 60]); print(k, flush=True)
    ok = [k for k, c in enumerate(C) if c is not None and (c[2] > 0).mean() > .95]
    np.savez_compressed(f, id=[X[k]["id"] for k in ok], t=[X[k]["properties"]["datetime"] for k in ok], plat=[X[k]["properties"]["platform"] for k in ok], cloud=[X[k]["properties"]["eo:cloud_cover"] for k in ok], chips=np.stack([C[k] for k in ok])); print("Landsat saved", len(ok), flush=True)
print("DONE", flush=True)
