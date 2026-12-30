"""Print the layout of the ITS_LIVE cube, using zarr directly (dask is not installed)."""
import zarr

U = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
g = zarr.open_group(U, mode="r")
for k in g.array_keys():
    a = g[k]
    print(k, a.shape, a.chunks, a.dtype)
x, y = g["x"][:], g["y"][:]
print(x[0], x[-1], y[0], y[-1])
import numpy as np
md = g["mid_date"]
t = md[:]
print(dict(md.attrs), t.min(), t.max())
sat = g["satellite_img1"][:]
print(np.unique(sat, return_counts=True))
