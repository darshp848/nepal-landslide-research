"""E1 (exploratory): false motion caused by the change of sun position alone, from a relit copy of the 12 Aug 2026 image."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, track, pairs
from scipy import ndimage as ndi
D = f"{ol.DATA}/wide/"; FA, FB = D + "2026-08-12_2c_119.npz", D + "2026-08-24_2a_119.npz"; R = {r["id"]: r for r in ol.unique_rows()}
B = ol.WIDE; big = (B[0] - 4000, B[1] - 4000, B[2] + 4000, B[3] + 4000); dem = ndi.gaussian_filter(np.nan_to_num(ol.dem_on(big, 10)), 1)


def shade(az, el):
    a, e = np.radians(az), np.radians(el); gy, gx = np.gradient(dem, 10); gy = -gy                    # gx east, gy north
    s = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); c = (-gx * s[0] - gy * s[1] + s[2]) / np.sqrt(1 + gx ** 2 + gy ** 2)
    lit = np.ones(dem.shape, bool); J, I = np.mgrid[:dem.shape[0], :dem.shape[1]]
    for k in range(1, 160):                                                                            # march towards the sun, 20 m steps
        d = 20. * k; h = ndi.map_coordinates(dem, [J - d * np.cos(a) / 10, I + d * np.sin(a) / 10], order=1, mode="nearest"); lit &= h < dem + d * np.tan(e) + 3
    s_ = np.clip(c, 0, None) * ndi.gaussian_filter(lit.astype("f4"), .7); return s_[400:-400, 400:-400]


za, zb = np.load(FA), np.load(FB); ra, rb = R[str(za["id"])], R[str(zb["id"])]; print("sun", ra["sunaz"], ra["sunel"], "->", rb["sunaz"], rb["sunel"])
SA, SB = shade(ra["sunaz"], ra["sunel"]), shade(rb["sunaz"], rb["sunel"]); amb = .25
print("rendering changed by (mean abs, max)", np.abs(SB - SA).mean().round(3), np.abs(SB - SA).max().round(2))
obs = pairs.run(FA, FB)
def test(A, A2, name):
    e, n, c = track.shift(A, A2, pairs.JS, pairs.IS); ok = (c >= .6) & (np.hypot(e, n) < 80); rows = []
    for k in pairs.NAMES:
        m = pairs.LAB == k; q = m & ok; o = obs["z"][k]; g = q.sum() >= m.sum() / 2
        rows.append(dict(test=name, patch=k, pred_e=np.median(e[q]) if g else np.nan, pred_n=np.median(n[q]) if g else np.nan, obs_e=o[0], obs_n=o[1]))
    t = pd.DataFrame(rows).astype({"obs_e": float, "obs_n": float}); print("\n" + name); print(t[~t.patch.str[1:].str.isdigit()].round(2).to_string()); r = t[t.patch.str.match(r"R\d")].dropna()
    p, o = r[["pred_e", "pred_n"]].values, r[["obs_e", "obs_n"]].values; L0, L1 = np.hypot(*o.T), np.hypot(*(o - p).T)
    cc = np.corrcoef(p.ravel(), o.ravel())[0, 1] if p.std() > 0 else np.nan
    print("rock controls", len(r), "correlation", np.round(cc, 2), "| 95th pct before/after", np.percentile(L0, 95).round(2), np.percentile(L1, 95).round(2), "| predicted size median/95th", np.median(np.hypot(*p.T)).round(2), np.percentile(np.hypot(*p.T), 95).round(2)); return t
T = [test(track.hp(za["nir"]), track.hp(za["nir"] * (SB + amb) / (SA + amb)), "E1 relit image"), test(track.hp((SA + amb) * 3000), track.hp((SB + amb) * 3000), "E1b shading only")]
pd.concat(T).to_csv(f"{ol.OUT}/crossfield_e1_relight.csv", index=False, float_format="%.3f")
