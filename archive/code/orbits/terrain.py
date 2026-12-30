"""Share of steep, high ground each radar constellation could see well, on the 30 m terrain (random sample), and the same for the slope that failed.
usage: python -X utf8 code/orbits/terrain.py
Same box and bar as notes/radar.md: 200 x 100 km, above 4000 m, steeper than 30 degrees; well seen = no layover or shadow, not badly squeezed, not grazing
(local incidence at most 75 degrees), >= 0.3 of downslope motion along the line of sight. Shadow and layover thrown by other slopes: rays of 6 km each way."""
import csv, json, math, re, sys
import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.warp import transform as wt, transform_geom
sys.path.insert(0, "code/orbits")
import passes as P

with rasterio.open("data/radar/dem30.tif") as d:
    z = d.read(1).astype("f4"); tr, crs = d.transform, d.crs
gy, gx = np.gradient(z, abs(tr.e), tr.a); gy = -gy                                # gy: change towards north
sl = np.degrees(np.arctan(np.hypot(gx, gy))).astype("f4"); asp = (np.degrees(np.arctan2(-gx, -gy)) % 360).astype("f4"); del gx, gy
(cx,), (cy,) = wt("EPSG:4326", crs, [P.LON], [P.LAT]); H, W = z.shape
X = tr.c + (np.arange(W) + .5) * tr.a; Y = tr.f + (np.arange(H) + .5) * tr.e
box = (abs(X - cx) <= 100e3)[None, :] & (abs(Y - cy) <= 50e3)[:, None] & (z > 4000) & (sl > 30); idx = np.flatnonzero(box); print("steep high ground", round(len(idx) * tr.a ** 2 / 1e6), "km2")
np.random.default_rng(1).shuffle(idx); idx = idx[:40000]
g = json.load(open("data/cloud/optical/optical_all/optical_scar_outline.geojson"))
geo = [transform_geom("EPSG:4326", crs, f["geometry"]) for f in g["features"] if f["properties"]["zone"] == "scar"]
m = rasterize([(q, 1) for q in geo], z.shape, transform=tr).astype(bool); i2 = np.flatnonzero(m); i2 = i2[::max(1, len(i2) // 5000)]
a2 = np.radians(asp.ravel()[i2]); print("scar pixels", m.sum(), "median slope", round(float(np.median(sl.ravel()[i2])), 1), "faces", round(float(np.degrees(np.arctan2(np.sin(a2).mean(), np.cos(a2).mean())) % 360)))
Q = np.concatenate([idx, i2]); QS, QA = sl.ravel()[Q].astype(float), asp.ravel()[Q].astype(float); q_r, q_c = np.divmod(Q, W); q_z = z.ravel()[Q]; n1 = len(idx); CACHE = {}


def full(inc, az):
    """Well seen, with shadow and layover from the terrain along the line of sight."""
    if (inc, az) in CACHE:
        return CACHE[inc, az]
    th, ph = math.radians(inc), math.radians(az); s, a = np.radians(QS), np.radians(QA)
    los = (-math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th))
    ok = P.good(QS, QA, inc, az) & (np.sin(s) * np.sin(a) * los[0] + np.sin(s) * np.cos(a) * los[1] + np.cos(s) * los[2] >= math.cos(math.radians(75)))
    for k in list(range(1, 60)) + list(range(60, 201, 3)):                       # k pixels of 30 m; + away from the radar, - towards it
        for sg in (1, -1):
            j = np.flatnonzero(ok); r = np.rint(q_r[j] - sg * k * math.cos(ph)).astype(int); c = np.rint(q_c[j] + sg * k * math.sin(ph)).astype(int)
            inn = (r >= 0) & (r < H) & (c >= 0) & (c < W); dz = np.where(inn, z[r.clip(0, H - 1), c.clip(0, W - 1)] - q_z[j], 0); x = 30. * k
            if sg > 0:
                bad = x * math.sin(th) - dz * math.cos(th) <= 0                      # farther ground that is nearer in range
            else:
                bad = (-x * math.sin(th) - dz * math.cos(th) >= 0) | (dz >= x / math.tan(th))   # nearer ground farther in range, or blocking the view
            ok[j[bad & inn]] = False
    CACHE[inc, az] = ok
    return ok


T = P.tles(); G = {}
for name, (pat, lo, hi, sides, band) in P.SPEC.items():
    V = {}
    for n, a, b in T:
        if re.search(pat, n):
            for q in P.passes(a, b):
                if lo <= q[1] <= hi and q[3] in sides:
                    k = (round(q[1] / 4) * 4, round(q[2] / 10) * 10 % 360); V[k] = V.get(k, 0) + 1
    G[name] = V


def seen(V):
    o = np.zeros(len(Q), bool)
    for k in V:
        o |= full(*k)
    return o


def sc(k):
    return full(*k)[n1:].mean()


print("different views to test:", len({k for V in G.values() for k in V}), flush=True)
a1, a3 = seen(G["Sentinel-1 C/D"]), seen(G["NISAR"]); s1, ni = a1[:n1], a3[:n1]; hid = ~(s1 | ni); both2 = (a1 | a3)[n1:]
print(f"CHECK hidden, here against the full study: Sentinel-1 {100*(~s1).mean():.1f} (28.5), NISAR {100*(~ni).mean():.1f} (30.5), both {100*hid.mean():.1f} (20.3); scar unseen by both {100*(~both2).mean():.0f} (44)", flush=True)
rows = []
for name, V in G.items():
    o = seen(V)[:n1]; best = max(V, key=sc); good = [k for k in V if sc(k) >= .6]
    rows.append(dict(name=name, seen_well=round(100 * o.mean(), 1), hidden_with_s1_nisar=round(100 * (hid & ~o).mean(), 1), scar_best=round(100 * sc(best)),
                     scar_best_view=f"{best[0]} deg, looking {best[1]}", scar_good_passes_per_day=round(sum(V[k] for k in good) / P.DAYS, 2)))
rows.sort(key=lambda r: r["hidden_with_s1_nisar"])
with open("data/orbits/terrain.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
print("name | seen well % | still hidden with S1+NISAR+this % | best single view of scar % | view | passes a day seeing >=60 % of scar")
for r in rows:
    print(" | ".join(str(v) for v in r.values()))
allv = sorted({k for V in G.values() for k in V}, key=lambda k: -sc(k))[:8]
print("best looks at the scar:", [(k, round(100 * sc(k))) for k in allv])
json.dump({f"{k[0]},{k[1]}": [float(full(*k)[:n1].mean()), float((full(*k)[:n1] & hid).mean()), float(sc(k))] for k in CACHE}, open("data/orbits/views.json", "w"))
