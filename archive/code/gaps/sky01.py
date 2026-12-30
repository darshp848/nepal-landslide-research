"""SKY01: sky view and Iridium waiting time from planned river sites. Rule: data/gaps/SKY01.md (hashed first)."""
import csv, hashlib, pathlib, re, sys
from datetime import datetime, timedelta, timezone
import numpy as np, rasterio
from rasterio.warp import transform as tr
from sgp4.api import Satrec, SatrecArray, jday

R = pathlib.Path(__file__).resolve().parents[2]
for f in ("data/gaps/SKY01.md", "code/gaps/sky01.py"):
    print(hashlib.sha256((R / f).read_bytes()).hexdigest()[:16], f)
RE = 6371000.0; AZ = np.arange(0, 360, 3); STEP = 10; NEED = 2  # NEED steps of 10 s = 20 s in a row

d = rasterio.open(R / "data/radar/dem30.tif"); Z = d.read(1).astype("f4"); T = d.transform
geo = d.crs.is_geographic; print("terrain", d.crs, d.shape, [round(v, 3) for v in d.bounds])
mid = 28.3
cy = abs(T.e) * (111320 if geo else 1); cx = T.a * (111320 * np.cos(np.radians(mid)) if geo else 1)


def rc(lat, lon):
    x, y = (lon, lat) if geo else [v[0] for v in tr("EPSG:4326", d.crs, [lon], [lat])]
    c, r = ~T * (x, y); return int(r), int(c)


def horizon(r, c, h=3.0):
    s = np.arange(60, 30000, 30.0); out = np.empty(len(AZ))
    for i, a in enumerate(np.radians(AZ)):
        rr = (r - s * np.cos(a) / cy).round().astype(int); cc = (c + s * np.sin(a) / cx).round().astype(int)
        ok = (rr >= 0) & (rr < Z.shape[0]) & (cc >= 0) & (cc < Z.shape[1])
        dz = Z[rr[ok], cc[ok]] - (Z[r, c] + h) - s[ok] ** 2 / (2 * RE); out[i] = np.degrees(np.arctan2(dz, s[ok])).max() if ok.any() else 0
    return np.maximum(out, 0)


# sites
S = {}
for q in csv.DictReader(open(R / "data/cloud/flownet/flownet_all/flownet_sites.csv", encoding="utf-8-sig")):
    if q["country"] == "Nepal": S.setdefault((float(q["lat"]), float(q["lon"])), (q["valley"], q["nearest_place"]))
sites = []
for (la, lo), (v, p) in S.items():
    r, c = rc(la, lo); k = int(800 / cy)
    if not (k < r < Z.shape[0] - k and k < c < Z.shape[1] - k): continue
    w = Z[r - k:r + k + 1, c - k:c + k + 1]; i, j = np.unravel_index(np.argmin(np.where(w > 0, w, 9e9)), w.shape); sites.append((v, p, la, lo, r - k + i, c - k + j))
print(len(S), "distinct Nepal sites,", len(sites), "inside the terrain map")

# satellites, positions relative to one centre point per valley group are not enough: do each site
L = (R / "data/orbits/active.tle").read_text().splitlines(); sats = []
for i in range(0, len(L) - 2):
    m = re.match(r"^IRIDIUM (1\d\d)\b", L[i].strip())
    if m and L[i + 1].startswith("1 "): sats.append(Satrec.twoline2rv(L[i + 1], L[i + 2]))
t0 = datetime(2026, 12, 24, 6, tzinfo=timezone.utc); n = 86400 // STEP
J = [jday(*(t0 + timedelta(seconds=STEP * k)).timetuple()[:6]) for k in range(n)]; jd = np.array([a for a, _ in J]); fr = np.array([b for _, b in J])
e, P, _ = SatrecArray(sats).sgp4(jd, fr); P[e != 0] = np.nan; print(len(sats), "Iridium satellites,", int((e != 0).sum()), "bad positions")
g = np.radians((280.46061837 + 360.98564736629 * (jd + fr - 2451545.0)) % 360); cg, sg = np.cos(g), np.sin(g)
E = np.stack([P[..., 0] * cg + P[..., 1] * sg, -P[..., 0] * sg + P[..., 1] * cg, P[..., 2]], -1) * 1000  # earth-fixed, m


def look(lat, lon, h, X):
    a, b = np.radians(lat), np.radians(lon); o = (RE + 0 * h) * 0 + 0
    N = 6378137 / np.sqrt(1 - 0.00669438 * np.sin(a) ** 2); o = np.array([(N + h) * np.cos(a) * np.cos(b), (N + h) * np.cos(a) * np.sin(b), (N * (1 - 0.00669438) + h) * np.sin(a)])
    v = X - o; ea = -np.sin(b) * v[..., 0] + np.cos(b) * v[..., 1]
    no = -np.sin(a) * np.cos(b) * v[..., 0] - np.sin(a) * np.sin(b) * v[..., 1] + np.cos(a) * v[..., 2]
    up = np.cos(a) * np.cos(b) * v[..., 0] + np.cos(a) * np.sin(b) * v[..., 1] + np.sin(a) * v[..., 2]
    return np.degrees(np.arctan2(up, np.hypot(ea, no))), np.degrees(np.arctan2(ea, no)) % 360


def waits(el, az, hor):
    lim = np.maximum(8.2, np.interp(az, np.append(AZ, 360), np.append(hor, hor[0])) + 2); up = el >= lim          # satellites x times
    good = up.copy()
    for k in range(1, NEED): good[:, :-k] &= up[:, k:]; good[:, -k:] = False
    a = good.any(0); idx = np.where(a)[0]; w = np.full(len(a), np.inf); pos = np.searchsorted(idx, np.arange(len(a))); has = pos < len(idx); w[has] = (idx[pos[has]] - np.arange(len(a))[has]) * STEP
    m = np.arange(len(a)) < len(a) - 360  # last hour only serves as look-ahead
    return w[m]


GEO = np.array([42164000 * np.cos(np.radians(83.5)), 42164000 * np.sin(np.radians(83.5)), 0.0]); out = []
for v, p, la, lo, r, c in sites:
    el, az = look(la, lo, float(Z[r, c]), E); rec = dict(valley=v, near=p, lat=la, lon=lo, bank_m=round(float(Z[r, c])))
    H = horizon(r, c); w = waits(el, az, H); ge, ga = look(la, lo, float(Z[r, c]), GEO)
    rec |= dict(mean_horizon_deg=round(H.mean(), 1), late_pct=round(100 * np.mean(w > 120), 2), p95_wait_s=np.percentile(w, 95), longest_wait_s=w.max(), still_sat_ok=bool(ge >= np.interp(ga, np.append(AZ, 360), np.append(H, H[0])) + 2))
    for rad, name in ((500, "r500"), (1000, "r1000")):
        k = int(rad / cy); best = None
        for i in range(-k, k + 1, 4):
            for j in range(-k, k + 1, 4):
                if (i * cy) ** 2 + (j * cx) ** 2 > rad ** 2 or not (0 <= r + i < Z.shape[0] and 0 <= c + j < Z.shape[1]): continue
                hh = horizon(r + i, c + j).mean()
                if best is None or hh < best[0]: best = (hh, r + i, c + j)
        w2 = waits(el, az, horizon(best[1], best[2])); rec |= {name + "_late_pct": round(100 * np.mean(w2 > 120), 2), name + "_climb_m": round(float(Z[best[1], best[2]] - Z[r, c]))}
    out.append(rec)
with open(R / "data/gaps/sky01.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
A = lambda k: np.array([o[k] for o in out], float)
ok = A("late_pct") <= 5; print(f"\nriver bank: {ok.sum()} of {len(ok)} sites pass ({ok.mean():.0%}); mean horizon {A('mean_horizon_deg').mean():.0f} deg; late share median {np.median(A('late_pct')):.1f} %, worst {A('late_pct').max():.1f} %; longest wait {A('longest_wait_s').max():.0f} s")
for k in ("r500", "r1000"):
    q = A(k + "_late_pct") <= 5; print(f"best spot within {k[1:]} m: {q.sum()} of {len(q)} pass; climb median {np.median(A(k+'_climb_m')):.0f} m")
print("satellite standing still over 83.5 E visible:", int(A("still_sat_ok").sum()), "of", len(out))
flat = waits(*look(28.2, 85.3, 1500.0, E), np.zeros(len(AZ))); print(f"control, flat ground: late {100*np.mean(flat>120):.2f} %, longest wait {flat.max():.0f} s")
print("verdict:", "works" if ok.mean() >= .9 else "needs a relay" if ok.mean() < .7 else "check each site")
