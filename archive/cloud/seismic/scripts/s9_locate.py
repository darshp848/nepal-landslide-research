"""Collapse and second slide: envelope-step picks and grid location. Final-hours events: hand picks (P, S) at KKN, EVN, R3B1E."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s4_features import load
import pandas as pd
from scipy.signal import butter, sosfiltfilt
SE = pd.read_csv("stations_event_day.csv").set_index("sta"); SE = SE[SE.net != "SY"]
def lenv(sta):
    r = SE.loc[sta]; loc = {"NQ": "01", "AM": "00"}.get(r.net, "--"); f = f"{CACHE}/{r.net}.{sta}/{r.net}.{sta}.{loc}.{r.channel}.20260826T023000.14400.mseed"
    t0, sr, x = load(f); bad = np.isnan(x); x = x - np.nanmedian(x); x[bad] = 0
    y = sosfiltfilt(butter(4, [1.5, 6], "band", fs=sr, output="sos"), x); k = int(sr / 2); m = len(y) // k
    e = np.sqrt((y[: m * k].reshape(m, k) ** 2).mean(1)); b = bad[: m * k].reshape(m, k).any(1); e[b] = np.nan
    return t0, np.log(pd.Series(e).rolling(6, center=True, min_periods=2).mean().values)
def step(sta, t, a, b):
    """time (s after t) and size of the largest rise: mean log level of the next 8 s minus the previous 8 s"""
    t0, e = lenv(sta); i0 = int((t - t0) * 2); n = 16; best = (np.nan, -9)
    for i in range(i0 + int(a * 2), i0 + int(b * 2)):
        p, q = e[i - n:i], e[i:i + n]
        if np.isnan(p).any() or np.isnan(q).any(): continue
        d = q.mean() - p.mean()
        if d > best[1]: best = ((i - i0) / 2, d)
    i = i0 + int(a * 2); nz = np.nanmedian(e[i0 - 600:i0 - 60]) if i0 < len(e) else np.nan
    if i0 + 400 > len(e): return np.nan, 0, 0
    return best[0], best[1], np.nanmax(e[i0:i0 + 400]) - nz
LA, LO = np.meshgrid(np.arange(27.4, 29.2, .02), np.arange(84.4, 87.0, .02), indexing="ij")
def dist(la, lo): return 111.19 * np.hypot(LA - la, (LO - lo) * np.cos(np.radians(28.2)))
def grid(obs):
    """obs: (lat, lon, time s, slowness s/km); L1 misfit with free origin time"""
    P = np.array([t - dist(a, o) * s for a, o, t, s in obs]); t0 = np.median(P, 0); mis = np.abs(P - t0).mean(0); i = np.unravel_index(mis.argmin(), mis.shape); return LA[i], LO[i], t0[i], mis[i], mis
def off(la, lo):
    d, az, _ = gps2dist_azimuth(LAT, LON, la, lo); return d / 1e3, az
if __name__ == "__main__":
    out = []
    for nm, t, stas in (("collapse", T("2026-08-26T02:52:10"), None), ("second slide", T("2026-08-26T06:00:35"), None)):
        rows = []
        for s in SE.index[(SE["coverage_0230_0630"] > .3) & (SE.dist_km < 270)]:
            d = SE.loc[s].dist_km; dt = 0 if nm == "collapse" else -70
            p, h, sn = step(s, t, dt + d / 6 - 5, dt + d / 3.4 + 95 if nm != "collapse" else d / 3.4 + 45)
            rows.append((s, d, p, h, sn)); 
        D = pd.DataFrame(rows, columns="sta dist_km step_s rise snr".split()); D["use"] = (D.rise > np.log(1.6)) & (D.snr > np.log(3)); print(nm); print(D.round(2).to_string())
        U = D[D.use]
        if len(U) < 4: continue
        x = U.dist_km.values; y = U.step_s.values; g = [(np.abs(y - a - x * b).sum(), a, b) for a in np.arange(-80, 80, .5) for b in np.arange(.12, .4, .002)]; g = min(g)
        print(nm, f"L1 line: step time = {g[1]:.1f} s + dist x {g[2]:.3f} s/km -> {1/g[2]:.2f} km/s, mean |residual| {g[0]/len(x):.1f} s, burst at {(t+g[1]).isoformat()[:21]}")
        if nm != "collapse": continue
        U = U[np.abs(y - g[1] - x * g[2]) <= 6]; print(" picks within 6 s of the line:", len(U), "dropped:", [q for q in D[D.use].sta if q not in set(U.sta)])
        for v in (5.6, 6.0, 6.4):
            obs = [(SE.loc[r.sta].lat, SE.loc[r.sta].lon, r.step_s, 1 / v) for r in U.itertuples()]; la, lo, t0, m, _ = grid(obs)
            rng = np.random.default_rng(0); B = np.array([grid([obs[i] for i in rng.integers(0, len(obs), len(obs))])[:3] for _ in range(200)])
            q = [off(a, b)[0] for a, b, _ in B]; print(nm, f"v={v} lat {la:.2f} lon {lo:.2f} offset {off(la, lo)[0]:.0f} km az {off(la, lo)[1]:.0f}, step origin {(t + t0).isoformat()[:19]}, misfit {m:.1f} s, bootstrap sd lat {B[:,0].std()*111:.0f} km lon {B[:,1].std()*98:.0f} km, origin sd {B[:,2].std():.1f} s")
            out.append(dict(event=nm, v=v, lat=la, lon=lo, offset_km=round(off(la, lo)[0], 1), origin=(t + t0).isoformat()[:21], misfit_s=round(m, 2), n=len(U)))
    k, e, r = [tuple(SE.loc[s][["lat", "lon"]]) for s in ("KKN", "EVN", "R3B1E")]
    PK = {"01:02:31": [(k, -8.0, "P"), (k, -1.5, "S"), (e, 3.5, "P"), (e, 18.7, "S")],
          "01:04:41": [(k, -7.9, "P"), (k, -1.0, "S"), (e, 3.9, "P"), (e, 19.2, "S"), (r, -9.5, "P"), (r, -3.5, "S")],
          "02:35:31": [(k, -8.0, "P"), (k, -1.2, "S"), (e, 3.5, "P"), (e, 18.5, "S"), (r, -10.0, "P"), (r, -4.5, "S")]}
    rng = np.random.default_rng(0)
    for h, p in PK.items():
        sol = []
        for i in range(400):
            vp = 6.0 if i == 0 else rng.uniform(5.6, 6.3); vs = vp / (1.73 if i == 0 else rng.uniform(1.70, 1.76))
            sol.append(grid([(s[0], s[1], t + (0 if i == 0 else rng.normal(0, .8)), 1 / (vp if w == "P" else vs)) for s, t, w in p])[:4])
        B = np.array(sol); o = [off(a, b)[0] for a, b in B[:, :2]]
        print(h, f"best {B[0,0]:.2f} {B[0,1]:.2f} offset {o[0]:.0f} km, misfit {B[0,3]:.2f} s; Monte Carlo offset from slope median {np.median(o):.0f} km, 95% {np.percentile(o,95):.0f} km")
        out.append(dict(event="26 Aug " + h, v="P 6.0/S 3.47", lat=B[0,0], lon=B[0,1], offset_km=round(o[0], 1), origin=(T("2026-08-26T" + h) + B[0,2]).isoformat()[:21], misfit_s=round(B[0,3], 2), n=len(p), mc_offset95_km=round(np.percentile(o, 95), 1)))
    pd.DataFrame(out).to_csv("locations.csv", index=False)
