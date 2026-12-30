"""recheck, item 4: steep high ground seen by nobody, own geometry on Copernicus DEM GLO-30 (AWS open data) and today's CelesTrak orbits.
Unlike the original: looks are worked out separately for each 20 x 20 km cell (not once for the whole 200 x 100 km box) and at the exact angles (not rounded to 4 and 10 degrees).
usage: python orbits_mine.py OUTDIR"""
import sys, os, math, re, json, time, requests, numpy as np, pandas as pd, rasterio, multiprocessing as mp
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling, transform as wt, calculate_default_transform
from sgp4.api import Satrec, SatrecArray, jday
RC = os.environ.get("RC", "./work/cache") + "/orbits"; os.makedirs(RC, exist_ok=True); OUT = sys.argv[1]; LAT, LON = 28.288, 85.527
def dem():
    fn = RC + "/utm.npz"
    if not os.path.exists(fn):
        F = []
        for la in (27, 28, 29):
            for lo in (84, 85, 86):
                n = f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM"; p = f"{RC}/{n}.tif"
                if not os.path.exists(p): r = requests.get(f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif", timeout=300); r.raise_for_status(); open(p, "wb").write(r.content)
                F.append(rasterio.open(p))
        z, t = merge(F); (cx,), (cy,) = wt("EPSG:4326", "EPSG:32645", [LON], [LAT]); W, H = 8000, 4600; T = rasterio.transform.from_origin(cx - W * 15, cy + H * 15, 30, 30); o = np.zeros((H, W), "f4")
        reproject(z[0], o, src_transform=t, src_crs="EPSG:4326", dst_transform=T, dst_crs="EPSG:32645", resampling=Resampling.bilinear); np.savez(fn, z=o, x0=cx - W * 15, y0=cy + H * 15, cx=cx, cy=cy)
    return np.load(fn)
def tles():
    fn = RC + "/active.tle"
    if not os.path.exists(fn):                        # the full list was cut off by the server, so one small request per group
        o = ""
        for nm in ("SENTINEL-1", "NISAR", "ICEYE", "CAPELLA", "STRIX", "QPS", "UMBRA"):
            for i in range(5):
                try: r = requests.get("https://celestrak.org/NORAD/elements/gp.php", params=dict(NAME=nm, FORMAT="tle"), timeout=60); r.raise_for_status(); break
                except requests.RequestException: time.sleep(5 * 2 ** i)
            o += r.text.replace("\r", "").strip() + "\n"; time.sleep(2)
        open(fn, "w").write(o)
    L = open(fn).read().splitlines(); return [(L[i].strip(), L[i + 1], L[i + 2]) for i in range(0, len(L) - 2, 3)]
S = {  # pattern, lowest and highest incidence, side. "typed" = the original's numbers; "makers" = what I found in makers' or agencies' documents (see recheck.md)
 "Sentinel-1": (r"^SENTINEL-1[CD]", (29, 46), (29, 46), "R"), "NISAR": (r"^NISAR", (33, 47), (33, 47), "L"), "ICEYE": (r"^ICEYE", (20, 40), (15, 35), "RL"), "Capella": (r"^CAPELLA", (25, 50), (25, 40), "RL"),
 "Synspective StriX": (r"^STRIX", (15, 45), (15, 45), "RL"), "iQPS": (r"^QPS", (15, 45), (15, 45), "RL"), "Umbra": (r"^UMBRA", (15, 60), (15, 60), "RL")}
if os.path.exists(OUT + "/orbit_angles.json"):
    for k, v in json.load(open(OUT + "/orbit_angles.json")).items(): S[k] = (S[k][0], S[k][1], tuple(v["range"]), S[k][3])
START = (2026, 12, 24, 0, 0, 0); DAYS, DT = 16, 10.
def looks(sats, pts):
    """for every ground point: closest-approach looks (incidence, direction of view, side, satellite)"""
    a, e2 = 6378.137, 6.69437999014e-3; jd, f0 = jday(*START); t = np.arange(0, DAYS * 86400, DT); th = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0 + f0 + t / 86400)) % 360); out = [[] for _ in pts]
    G = []
    for la, lo, h in pts:
        p, l = math.radians(la), math.radians(lo); n = a / math.sqrt(1 - e2 * math.sin(p) ** 2); G.append((np.array([(n + h) * math.cos(p) * math.cos(l), (n + h) * math.cos(p) * math.sin(l), (n * (1 - e2) + h) * math.sin(p)]), np.array([-math.sin(l), math.cos(l), 0]), np.array([-math.sin(p) * math.cos(l), -math.sin(p) * math.sin(l), math.cos(p)]), np.array([math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p)])))
    for name, l1, l2 in sats:
        e, r, _ = Satrec.twoline2rv(l1, l2).sgp4_array(np.full(len(t), jd), f0 + t / 86400)
        if e.any(): continue
        R = np.c_[np.cos(th) * r[:, 0] + np.sin(th) * r[:, 1], -np.sin(th) * r[:, 0] + np.cos(th) * r[:, 1], r[:, 2]]
        for q, (P, E, N, Up) in enumerate(G):
            D = R - P; d2 = (D * D).sum(1); k = np.flatnonzero((d2[1:-1] < d2[:-2]) & (d2[1:-1] <= d2[2:]) & (d2[1:-1] < 2000 ** 2)) + 1
            for i in k:
                y0, y1, y2 = d2[i - 1:i + 2]; w = .5 * (y0 - y2) / (y0 - 2 * y1 + y2); V = (R[i + 1] - R[i - 1]) / 2; u = R[i] + w * V - P; u = u / np.linalg.norm(u); c = u @ Up
                if c <= .3: continue
                az = math.degrees(math.atan2(-(u @ E), -(u @ N))) % 360; head = math.degrees(math.atan2(V @ E, V @ N)) % 360; out[q].append((math.degrees(math.acos(c)), az, "R" if (az - head) % 360 < 180 else "L", name))
    return out
D = None
def view(a):
    """which sample pixels of a cell are well seen from (incidence, direction): slope test, then rays of 6 km towards and away from the radar"""
    cell, inc, az = a; z, rows, cols, n, H, W = D["z"], *D["cells"][cell], *D["z"].shape; th, ph = math.radians(inc), math.radians(az)
    g = np.array([math.sin(ph), math.cos(ph)]); los = np.array([-math.sin(th) * g[0], -math.sin(th) * g[1], math.cos(th)])          # ground to satellite: east, north, up
    down = np.c_[n[:, 0], n[:, 1], -(n[:, 0] ** 2 + n[:, 1] ** 2) / n[:, 2]]; down /= np.linalg.norm(down, axis=1)[:, None]              # steepest way down
    ci = n @ los; rise = -(n[:, 0] * g[0] + n[:, 1] * g[1]) / n[:, 2]; fore = np.arctan(rise)                                       # slope along the look direction, positive = facing the radar
    ok = (fore < th) & (np.sin(th - fore) >= .3) & (ci >= math.cos(math.radians(75))) & (np.abs(down @ los) >= .3); s, c = math.sin(th), math.cos(th); z0 = z[rows, cols]
    for m in np.r_[np.arange(1, 60), np.arange(60, 201, 3)]:
        for sg in (1, -1):
            j = np.flatnonzero(ok); r2 = np.rint(rows[j] - sg * m * g[1]).astype(int); c2 = np.rint(cols[j] + sg * m * g[0]).astype(int); inn = (r2 >= 0) & (r2 < H) & (c2 >= 0) & (c2 < W)
            dz = np.where(inn, z[r2.clip(0, H - 1), c2.clip(0, W - 1)] - z0[j], -1e5 if sg < 0 else 0); x = 30. * m
            ok[j[inn & ((x * s - dz * c <= 0) if sg > 0 else ((-x * s - dz * c >= 0) | (dz * s >= x * c)))]] = False              # layover from behind | layover from the front, or shadow
    return a, np.packbits(ok)
if __name__ == "__main__":
    d = dem(); z = d["z"]; gy, gx = np.gradient(z, 30.); gy = -gy; sl = np.degrees(np.arctan(np.hypot(gx, gy))); H, W = z.shape; X = float(d["x0"]) + 30 * (np.arange(W) + .5); Y = float(d["y0"]) - 30 * (np.arange(H) + .5)
    inb = (np.abs(X - d["cx"]) <= 1e5)[None] & (np.abs(Y - d["cy"]) <= 5e4)[:, None] & (z > 4000) & (sl > 30); I = np.flatnonzero(inb); print("steep high ground %.0f km2" % (len(I) * 9e-4)); idx = np.sort(np.random.default_rng(20261225).choice(I, 30000, replace=False)); r, c = np.divmod(idx, W)
    n = np.c_[-gx.ravel()[idx], -gy.ravel()[idx], np.ones(len(idx))]; n /= np.linalg.norm(n, axis=1)[:, None]; cid = ((X[c] - (d["cx"] - 1e5)) // 2e4).astype(int).clip(0, 9) * 10 + ((Y[r] - (d["cy"] - 5e4)) // 2e4).astype(int).clip(0, 4)
    U = np.unique(cid); cells, pts, ix = {}, [], {}
    for k in U:
        j = np.flatnonzero(cid == k); cells[k] = (r[j], c[j], n[j]); ix[k] = j; lo, la = wt("EPSG:32645", "EPSG:4326", [X[c[j]].mean()], [Y[r[j]].mean()]); pts.append((LAT, LON, 5.6) if os.environ.get("ONE_LOOK") else (la[0], lo[0], 5.2))       # ONE_LOOK=1: as the original, angles of the box centre used everywhere
    D = dict(z=z, cells=cells); T = tles(); print(len(T), "orbits;", "epoch of the first", T[0][1][18:32]); Lk = {}
    for g, (pat, *_ ) in S.items(): sats = [t for t in T if re.search(pat, t[0])]; Lk[g] = looks(sats, pts); print(g, len(sats), "satellites:", ", ".join(s[0] for s in sats)[:200], "| inclinations", sorted({round(float(s[2][8:16])) for s in sats}), flush=True)
    seen = {}
    def share(groups, which):
        o = np.zeros(len(idx), bool)
        for g in groups:
            lo, hi = S[g][1 + which]
            for q, k in enumerate(U):
                for inc, az, side, _ in Lk[g][q]:
                    if lo <= inc <= hi and side in S[g][3]: o[ix[k]] |= seen[k, round(inc), round(az / 3) * 3 % 360]
        return o
    J = {(k, round(i), round(a / 3) * 3 % 360) for g in S for q, k in enumerate(U) for i, a, s, _ in Lk[g][q] if min(S[g][1][0], S[g][2][0]) <= i <= max(S[g][1][1], S[g][2][1]) and s in S[g][3]}; print(len(J), "cell views", flush=True)
    with mp.get_context("fork").Pool(2) as p:
        for a, b in p.imap_unordered(view, sorted(J), chunksize=50): seen[a] = np.unpackbits(b, count=len(ix[a[0]])).astype(bool)
    R = []; boot = np.random.default_rng(1); cc = np.array([len(ix[k]) for k in U])
    def ci(h):          # resample whole 20-km cells
        s = np.array([h[ix[k]].sum() for k in U]); w = boot.integers(0, len(U), (4000, len(U))); return np.percentile(100 * s[w].sum(1) / cc[w].sum(1), [2.5, 97.5])
    for wh, lab in ((0, "typed angles"), (1, "makers' angles")):
        base = ~share(["Sentinel-1", "NISAR"], wh)
        for nm, h in [("Sentinel-1 alone", ~share(["Sentinel-1"], wh)), ("NISAR alone", ~share(["NISAR"], wh)), ("Sentinel-1 and NISAR", base)] + [("both and " + g, base & ~share([g], wh)) for g in S if g not in ("Sentinel-1", "NISAR")]: a = ci(h); R.append(dict(angles=lab, group=nm, unseen_pct=round(100 * h.mean(), 1), lo=round(a[0], 1), hi=round(a[1], 1)))
    R = pd.DataFrame(R); R.to_csv(OUT + ("/orbits_rebuilt_one_look.csv" if os.environ.get("ONE_LOOK") else "/orbits_rebuilt.csv"), index=False); print(R.to_string())
