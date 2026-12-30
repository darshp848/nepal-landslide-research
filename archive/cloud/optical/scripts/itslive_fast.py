"""Added afterwards (declared as such): ITS_LIVE trend against 30 glacier patches that move about as fast as the target (20-90 m/yr),
because the planned controls turned out to be mostly slow (median 2 m/yr), which makes a trend in m/yr per yr an unfair comparison."""
import os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, rasterio, zarr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi
from scipy.stats import theilslopes
os.environ["SSL_CERT_FILE"] = os.environ.get("CURL_CA_BUNDLE", "")
g = zarr.open_group("https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr", mode="r", storage_options={"client_kwargs": {"trust_env": True}})
x, y = g["x"][:], g["y"][:]; f = f"{ol.DATA}/itslive_fast.npz"; TGT = (355740, 3130390)
if not os.path.exists(f):
    A = (346000, 3113000, 376000, 3143000); T, sh = ol.grid(A, 120); v = np.zeros(sh, "f4")
    with rasterio.Env(**ol.ENV), rasterio.open("https://its-live-data.s3.amazonaws.com/velocity_mosaic/v2/static/cog/ITS_LIVE_velocity_120m_RGI14A_0000_v02_v.tif") as d:
        reproject(rasterio.band(d, 1), v, dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.nearest)
    v = np.where((v < 0) | (v > 5000), 0, v); v3 = ndi.median_filter(v, 3)
    B = (int(x[0] - 60), int(y[-1] - 60), int(x[-1] + 60), int(y[0] + 60)); dem = np.nan_to_num(ol.dem_on(B, 120))[:len(y), :len(x)]; ice = g["landice"][:] == 1
    gy, gx = np.gradient(ndi.uniform_filter(dem, 3), 120); slope = np.degrees(np.arctan(np.hypot(gx, gy))); fr = ndi.uniform_filter(ice.astype("f4"), 3)
    xs, ys = A[0] + 60 + 120 * np.arange(sh[1]), A[3] - 60 - 120 * np.arange(sh[0]); J = np.clip(np.rint((y[0] - ys) / 120).astype(int), 1, len(y) - 2); I = np.clip(np.rint((xs - x[0]) / 120).astype(int), 1, len(x) - 2)
    el, sl, fi = dem[np.ix_(J, I)], slope[np.ix_(J, I)], fr[np.ix_(J, I)]; X, Y = np.meshgrid(xs, ys)
    ok = (v3 >= 20) & (v3 <= 90) & (el > 4500) & (el < 5900) & (sl > 12) & (sl < 45) & (fi > .99) & (np.hypot(X - TGT[0], Y - TGT[1]) > 1500)
    D = np.where(ok, np.sqrt((np.log(np.maximum(v3, 1) / 45) / .4) ** 2 + ((el - 5042) / 300) ** 2 + ((sl - 30) / 8) ** 2), 99); print("candidates", ok.sum())
    pk = [(np.argmin(abs(y - TGT[1])), np.argmin(abs(x - TGT[0])))]
    while len(pk) < 31 and D.min() < 50:
        j, i = np.unravel_index(np.argmin(D), D.shape); pk.append((J[j], I[i])); D[np.hypot(X - xs[i], Y - ys[j]) < 1000] = 99
    r = ol.pmap(lambda a: g[a[1]][:, a[0][0] - 1:a[0][0] + 2, a[0][1] - 1:a[0][1] + 2], [(p, k) for p in pk for k in ("vx", "vy")], 4)
    np.savez_compressed(f, vx=np.stack(r[0::2], 1), vy=np.stack(r[1::2], 1), mid=g["mid_date"][:], dt=g["date_dt"][:], pk=np.array([(x[i], y[j], dem[j, i], slope[j, i]) for j, i in pk]))
z = np.load(f); yr = 1970 + z["mid"] / 365.2425; dt = z["dt"]; m = lambda a: np.where(a == -32767, np.nan, a).astype("f4"); n = z["vx"].shape[1]
vx, vy = m(z["vx"]).reshape(len(yr), n, 9), m(z["vy"]).reshape(len(yr), n, 9); YE = np.arange(2017, 2026); rows = []
rank = lambda a: f"{int((a[1:][np.isfinite(a[1:])] > a[0]).sum()) + 1} of {int(np.isfinite(a).sum())}"
for lab, lo, hi in (("60-400 d", 60, 400), ("300-400 d", 300, 400)):
    ok = (dt >= lo) & (dt <= hi); end = yr[ok & np.isfinite(vx[:, 0]).any(1)].max()
    def sp(k, a, b):
        s = ok & (yr >= a) & (yr < b); c = np.isfinite(vx[s, k]).sum(0) >= 15; q = np.where(c, np.hypot(np.nanmedian(vx[s, k], 0), np.nanmedian(vy[s, k], 0)), np.nan); return np.nanmean(q) if c.sum() >= 5 else np.nan
    V = np.array([[sp(k, a, a + 1) for a in YE] for k in range(n)]); L = np.array([sp(k, end - 1, 2100) for k in range(n)]); M = np.array([sp(k, 2017, 2100) for k in range(n)])
    use = np.isfinite(V) & (YE + 1 <= end + .25); tr = np.array([theilslopes(V[k][use[k]], YE[use[k]])[:4] if use[k].sum() >= 5 else (np.nan,) * 4 for k in range(n)])
    ch = L / np.nanmedian(V[:, YE < 2024], 1) - 1; rel = tr[:, 0] / M * 100
    print(f"\n{lab}: end {end:.2f}; target {np.round(V[0], 1)} last12 {L[0]:.1f} long {M[0]:.1f}; controls' speed 5/50/95 {np.nanpercentile(M[1:], [5, 50, 95]).round(0)}")
    print(" trend m/yr2", tr[0, [0, 2, 3]].round(2), "rank", rank(tr[:, 0]), "ctl", np.nanpercentile(tr[1:, 0], [5, 50, 95]).round(2), "| %/yr", rel[0].round(1), "rank", rank(rel), "ctl", np.nanpercentile(rel[1:], [5, 50, 95]).round(1), "| last/median-1 %", (ch[0] * 100).round(0), "rank", rank(ch), "ctl", (np.nanpercentile(ch[1:], [5, 50, 95]) * 100).round(0))
    r_ = V[1:] / np.nanmedian(V[1:], 1)[:, None] - 1; print(" control year-to-year scatter %", (1.4826 * np.nanmedian(abs(r_)) * 100).round(1), "target", (1.4826 * np.nanmedian(abs(V[0] / np.nanmedian(V[0]) - 1)) * 100).round(1))
    for k in range(n): rows.append(dict(pairs=lab, patch="TARGET" if k == 0 else f"F{k:02d}", x=z["pk"][k][0], y=z["pk"][k][1], elev=round(z["pk"][k][2]), slope=round(z["pk"][k][3], 1), speed=round(M[k], 1), trend=round(tr[k, 0], 2), trend_pct=round(rel[k], 1), last12=round(L[k], 1), last_change_pct=round(ch[k] * 100, 1), **{f"v{a}": round(b, 1) for a, b in zip(YE, V[k])}))
pd.DataFrame(rows).to_csv(f"{ol.OUT}/optical_itslive_speed_matched.csv", index=False)
