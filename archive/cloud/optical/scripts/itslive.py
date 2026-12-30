"""T1: ITS_LIVE v2 speed history of the source glacier against 30 comparable tongues, plus the rock spur against 30 ice-free slopes.
Control rule and the five-fastest-cells statistic follow the supplied start-up scripts; both are fixed in optical_test_plan.md."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, zarr
from scipy import ndimage as ndi
from scipy.stats import theilslopes
if os.environ.get("CURL_CA_BUNDLE"): os.environ["SSL_CERT_FILE"] = os.environ["CURL_CA_BUNDLE"]
U = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
g = zarr.open_group(U, mode="r", storage_options={"client_kwargs": {"trust_env": True}})
TARGET, SPUR, AREA = (355740, 3130390), (355520, 3129830), (340000, 3113000, 376000, 3143000)
x, y = g["x"][:], g["y"][:]
print(g["vx"].shape, g["vx"].chunks, x[[0, -1]], y[[0, -1]], flush=True)
f = f"{ol.DATA}/itslive.npz"
if not os.path.exists(f):
    ice = g["landice"][:] == 1
    B = (int(x[0] - 60), int(y[-1] - 60), int(x[-1] + 60), int(y[0] + 60))
    dem = ol.dem_on(B, 120)[:len(y), :len(x)]; dem = np.nan_to_num(dem)
    gy, gx = np.gradient(dem, 120); X, Y = np.meshgrid(x, y)
    def choose(tgt, n, feats, ok, sep):
        j0, i0 = np.argmin(abs(y - tgt[1])), np.argmin(abs(x - tgt[0]))
        D = np.sqrt(sum(((a - a[j0, i0]) / s) ** 2 for a, s in feats.values()))
        D = np.where(ok & (dem > 0) & (X > AREA[0]) & (X < AREA[2]) & (Y > AREA[1]) & (Y < AREA[3]) & (np.hypot(X - tgt[0], Y - tgt[1]) > 1500), D, 99)
        pk = [(j0, i0, 0.)]
        while len(pk) <= n:
            j, i = np.unravel_index(np.argmin(D), D.shape); 
            if D[j, i] > 50: break
            pk.append((j, i, float(D[j, i]))); D[np.hypot(X - x[i], Y - y[j]) < sep] = 99
        print({k: round(float(a[j0, i0]), 2) for k, (a, _) in feats.items()}, "worst distance", pk[-1][2]); return pk
    b5 = lambda a: ndi.uniform_filter(a.astype("f4"), 5, mode="nearest"); b3 = lambda a: ndi.uniform_filter(a.astype("f4"), 3, mode="nearest")
    el = b5(dem); sl = np.degrees(np.arctan(np.hypot(b5(gx), b5(gy)))); fr = b5(ice); ro = np.sqrt(np.maximum(b5(dem.astype("f8") ** 2) - b5(dem) ** 2, 0)); dr = el - ndi.minimum_filter(dem, 15)
    PG = choose(TARGET, 30, dict(elev=(el, 300), slope=(sl, 6), frac=(fr, .2), relief=(ro, 60), drop=(dr, 200)), (fr >= .4) & (fr <= .95), 1200)
    el3 = b3(dem); sl3 = np.degrees(np.arctan(np.hypot(b3(gx), b3(gy)))); fr3 = b3(ice)
    PR = choose(SPUR, 30, dict(elev=(el3, 300), slope=(sl3, 6)), fr3 == 0, 1200)
    mid, dt = g["mid_date"][:], g["date_dt"][:]; t0 = time.time()
    def grab(a):
        (j, i, _), k, h = a
        for q in range(4):
            try: return g[k][:, j - h:j + h + 1, i - h:i + h + 1]
            except Exception as e: print("retry", str(e)[:80], flush=True); time.sleep(3 * 2 ** q)
        raise RuntimeError("fetch failed")
    r = ol.pmap(grab, [(p, k, 2) for p in PG for k in ("vx", "vy")], 4); print("glacier", round(time.time() - t0), "s", flush=True)
    q = ol.pmap(grab, [(p, k, 1) for p in PR for k in ("vx", "vy")], 4); print("rock", round(time.time() - t0), "s", flush=True)
    np.savez_compressed(f, gvx=np.stack(r[0::2], 1), gvy=np.stack(r[1::2], 1), rvx=np.stack(q[0::2], 1), rvy=np.stack(q[1::2], 1), mid=mid, dt=dt,
                        pg=np.array([(x[i], y[j], el[j, i], sl[j, i], fr[j, i], d) for j, i, d in PG]), pr=np.array([(x[i], y[j], el3[j, i], sl3[j, i], fr3[j, i], d) for j, i, d in PR]),
                        sat=np.asarray(g["satellite_img1"][:]).astype(str), units=str(dict(g["mid_date"].attrs)))
print("DONE", flush=True)
