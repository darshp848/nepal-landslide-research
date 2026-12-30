"""Pull vx, vy for the target and 30 control patches (5x5 cells) from the ITS_LIVE cube into one npz."""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import zarr
from common import DATA

U = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
g = zarr.open_group(U, mode="r")
P = json.load(open(f"{DATA}/patches.json"))
meta = {k: g[k][:] for k in ("mid_date", "date_dt", "satellite_img1", "satellite_img2", "vx_error", "vy_error")}
t0 = time.time()


def one(a):
    p, k = a
    return g[k][:, p["j"] - 2:p["j"] + 3, p["i"] - 2:p["i"] + 3]


with ThreadPoolExecutor(6) as ex:
    r = list(ex.map(one, [(p, k) for p in P for k in ("vx", "vy")]))
vx, vy = np.stack(r[0::2], 1), np.stack(r[1::2], 1)        # time, patch, 5, 5
any_ok = (vx != -32767).any(axis=(1, 2, 3))
print("pairs with any data", any_ok.sum(), "of", len(any_ok), f"{time.time() - t0:.0f} s")
np.savez_compressed(f"{DATA}/itslive_patches.npz", vx=vx[any_ok], vy=vy[any_ok], ids=[p["id"] for p in P], **{k: v[any_ok] for k, v in meta.items()})
