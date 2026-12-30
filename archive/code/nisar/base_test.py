"""R07: do large offset readings scale with the perpendicular baseline, and what is left on the scar? Rule: data/nisar/rules/R07_baseline.md. Saved readings and crops only."""
import glob
import json
from collections import defaultdict

import geopandas as gpd
import numpy as np
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import stats

import lib
import rule
import watch
import watch_run as wr

BASE = json.load(open(f"{wr.O}/baselines.json"))["pairs"]
H_SAT = 747e3
out = {}


def ols(b, v):
    """Intercept, slope, standard error of the slope, residual scatter, degrees of freedom."""
    n = len(b)
    db = b - b.mean()
    sxx = (db ** 2).sum()
    s = (db * v).sum() / sxx
    a = v.mean() - s * b.mean()
    r = v - a - s * b
    sr = np.sqrt((r ** 2).sum() / (n - 2))
    return a, s, sr / np.sqrt(sxx), sr, n - 2


def height(b, inc):
    """Height error in metres for a slope b in cm per metre of baseline."""
    return abs(b) / 100 * H_SAT / np.cos(np.radians(inc)) * np.sin(np.radians(inc))


# ---------------------------------------------------------------- A. ordinary slopes
G = defaultdict(list)
for f in sorted(glob.glob(f"{wr.O}/goff/*.json")):
    g = json.load(open(f))
    k = f"{g['window']}_{g['d1']}_{g['d2']}"
    if g["kind"] != "event" and g["rows"]:
        G[g["window"], g["region"]].append((BASE[k], [q.get("down", np.nan) for q in g["rows"]]))
rec, sig = [], []
print("A. ordinary slopes; baselines per window (m):")
for (w, reg), l in G.items():
    B, V = np.array([q[0] for q in l]), np.array([q[1] for q in l], float)
    print(f"  {w:15s} {np.round(B).astype(int).tolist()}")
    for i in range(V.shape[1]):
        k = np.isfinite(V[:, i])
        if k.sum() < 8:
            continue
        b, v = B[k], V[k, i]
        a, s, se, sr, df = ols(b, v)
        big = np.abs(v) >= 40
        sig.append((reg, 2 * stats.t.sf(abs(s / se), df) < 0.01, big.any(), s))
        for j in np.where(big)[0]:
            m = np.arange(len(b)) != j
            ok = lambda bb: abs(v[j] - ols(bb[m], v[m])[1] * bb[j]) <= 0.5 * abs(v[j])  # noqa: E731
            sh = [ok(np.roll(b, q)) for q in range(1, len(b))]
            rec.append((reg, v[j], ok(b), np.mean(sh), ols(b[m], v[m])[1], b[j]))
sig = np.array(sig, dtype=object)
for nm, q in (("all outlines", sig), ("with a reading beyond 40 cm", sig[sig[:, 2].astype(bool)])):
    n1 = int(q[:, 1].astype(bool).sum())  # R07c: an object array adds booleans as "or", which printed "True" instead of a count
    out["scales " + nm] = [n1, len(q)]
    print(f"  slope differs from zero at the 1 % level, {nm}: {n1} of {len(q)} = {100 * n1 / len(q):.1f} % (1 % by chance)")
R = lambda f: [r for r in rec if f(r)]  # noqa: E731
regs = ["Himalaya", "Karakoram", "Pamir", "Alps", "Alaska", "Andes"]
for nm, f in [("downslope, all", lambda r: r[1] > 0), ("both signs, all", lambda r: True)] + [(f"downslope, {g}", lambda r, g=g: r[1] > 0 and r[0] == g) for g in regs]:
    q = R(f)
    if q:
        e, c = np.mean([r[2] for r in q]), np.mean([r[3] for r in q])
        out["explained " + nm] = dict(n=len(q), explained=float(e), control=float(c))
        print(f"  large readings {nm:22s} n {len(q):4d}: explained {100 * e:5.1f} %, shifted baselines {100 * c:5.1f} %, excess {100 * (e - c):+5.1f} points")
q = [height(r[4], 38.0) for r in rec if r[2]]
if q:
    out["height"] = [float(x) for x in np.percentile(q, [10, 50, 90])]
    print(f"  height error needed by the 'explained' readings: median {np.median(q):.0f} m, 10-90 % {np.percentile(q, 10):.0f} to {np.percentile(q, 90):.0f} m")

# ---------------------------------------------------------------- B. the scar and the matched slopes
w = wr.langtang()
x, y, epsg, T, S = wr.ground(w)
cd = watch.downhill(T)
P = sorted((p for p in w["pairs"] if p.get("goff")), key=lambda p: p["d1"])
Bp = np.array([BASE[f"{w['id']}_{p['d1']}_{p['d2']}"] for p in P])


def matched():
    """Positions of the 201 matched outlines of R03, by the code of attack6.py."""
    z = np.load(f"{lib.D}/gslcb40/098_20260726.npz")
    xb, yb = z["x"], z["y"]
    yy = yb[:len(yb) // 4 * 4].reshape(-1, 4).mean(1)
    p = [q for q in lib.pairs("098") if q["d1"] == "20260726"][-1]
    t, o = rule.terrain("098", p["file"]), lib.load(p)
    i, j = np.clip(np.round((o["y80"][0] - yy) / 80).astype(int), 0, 499), np.clip(np.round((xb - o["x80"][0]) / 80).astype(int), 0, 499)
    at = lambda k: t[k][np.ix_(i, j)]  # noqa: E731
    slope, gx, gy, hh, vis, rgi = at("slope"), at("gx"), at("gy"), at("h"), at("lay") + at("sha") < 0.5, at("rgi").astype(bool)
    shp, tr = slope.shape, from_origin(xb[0] - 20, yy[0] + 10, 40, 20)
    g = gpd.read_file(lib.SRC).to_crs(32645)
    SC = ~geometry_mask(g[g.zone == "scar"].geometry, shp, tr)
    near = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(1000), shp, tr)
    allow = vis & ~rgi
    r, c = np.where(SC)
    r0, c0 = r.min(), c.min()
    M = SC[r0:r.max() + 1, c0:c.max() + 1]

    def attrs(r, c):
        s = (slice(r, r + M.shape[0]), slice(c, c + M.shape[1]))
        v = M & vis[s]
        if v.sum() < 50:
            return None
        return float(np.median(slope[s][v])), float(np.degrees(np.arctan2(-gx[s][v].mean(), -gy[s][v].mean())) % 360), float(hh[s][v].mean()), float((M & allow[s]).sum() * 8e-4)

    a0, k = attrs(r0, c0), []
    for r in range(r0 % 10, shp[0] - M.shape[0], 10):
        for c in range(c0 % 5, shp[1] - M.shape[1], 5):
            if (near[r:r + M.shape[0], c:c + M.shape[1]] & M).any():
                continue
            a = attrs(r, c)
            if not a or a[3] < 0.083 or abs(a[0] - a0[0]) > 8 or abs((a[1] - a0[1] + 180) % 360 - 180) > 45 or abs(a[2] - a0[2]) > 700:
                continue
            if any(abs(r - q[0]) < M.shape[0] and abs(c - q[1]) < M.shape[1] for q in k):
                continue
            k.append((r, c))
    return [(lib.SX + 40.0 * (c - c0), lib.SY - 20.0 * (r - r0)) for r, c in k]


XY = [(lib.SX, lib.SY)] + matched()
O = [dict(r=int(np.argmin(abs(y - b))), c=int(np.argmin(abs(x - a))), aspect=watch.SCAR_ASPECT) for a, b in XY]
V, M_ = np.full((len(P), len(O)), np.nan), np.full((len(P), len(O)), np.nan)
for i, p in enumerate(P):
    q = np.load(f"{wr.O}/crops/{w['id']}_{p['d1']}_{p['d2']}.npz")["mm"]
    L = [np.where(a == -32768, np.nan, a / 1000.0).astype("f4") for a in q]
    ok = watch.valid(L, T)
    for j, o in enumerate(O):
        d = watch.read_offset(L, ok, cd, o)
        if "down" in d:
            V[i, j], M_[i, j] = d["down"], d["mad"]
t = [p["d1"] for p in P].index("20260726")
early = np.arange(len(P)) < t
print(f"\nB. matched outlines {len(O) - 1}; target baseline {Bp[t]:+.1f} m; earlier baselines {np.round(Bp[early]).astype(int).tolist()} (range {Bp[early].min():.0f} to {Bp[early].max():.0f}, sd {Bp[early].std():.0f})")
print("  scar readings", {p["d1"]: (round(Bp[i]), round(float(V[i, 0]), 1)) for i, p in enumerate(P)})


def correct(b, v, bt, vt):
    a, s, se, sr, df = ols(b, v)
    q = stats.t.ppf(0.975, df)
    left = vt - s * bt
    return dict(n=len(b), intercept=a, slope=s, se=se, scatter=sr, r2=1 - (sr ** 2 * df) / ((v - v.mean()) ** 2).sum(), part=s * bt, part_ci=[s * bt - q * abs(se * bt), s * bt + q * abs(se * bt)], left=left, err=float(np.hypot(se * bt, sr)),
                left_ci=[left - q * np.hypot(se * bt, sr), left + q * np.hypot(se * bt, sr)])


k = early & np.isfinite(V[:, 0])
s = correct(Bp[k], V[k, 0], Bp[t], V[t, 0])
out["scar"] = dict(reading=float(V[t, 0]), baseline=float(Bp[t]), **s)
print(f"  scar: {s['n']} earlier pairs, slope {100 * s['slope']:+.1f} +- {100 * s['se']:.1f} cm per 100 m, intercept {s['intercept']:+.1f}, scatter {s['scatter']:.1f} cm, R2 {s['r2']:.2f}")
print(f"  baseline part of the target {s['part']:+.1f} cm (95 % {s['part_ci'][0]:+.1f} to {s['part_ci'][1]:+.1f}); LEFT {s['left']:+.1f} +- {s['err']:.1f} cm (95 % {s['left_ci'][0]:+.0f} to {s['left_ci'][1]:+.0f})")
bb, vv = Bp[k], V[k, 0]
ts = float(np.median([(vv[j] - vv[i]) / (bb[j] - bb[i]) for i in range(len(bb)) for j in range(i) if abs(bb[j] - bb[i]) > 1]))
out["scar_theilsen_left"] = float(V[t, 0] - ts * Bp[t])
print(f"  median of pairwise slopes {100 * ts:+.1f} cm per 100 m, left {out['scar_theilsen_left']:+.1f} cm")
inc = float(np.nanmedian(T["inc"][O[0]["r"] - 3:O[0]["r"] + 4, O[0]["c"] - 3:O[0]["c"] + 4]))
out["height_needed"] = float(height(V[t, 0] / Bp[t], inc))
print(f"  incidence {inc:.1f} deg: a pure height error would have to be {out['height_needed']:.0f} m to give {V[t, 0]:.0f} cm at {Bp[t]:.0f} m; 100 m of height error give {10000 / height(1.0, inc) * Bp[t] / 100 * 1.0:.2f} cm")
C, raw = [], []
for j in range(1, len(O)):
    k = early & np.isfinite(V[:, j])
    if np.isfinite(V[t, j]) and k.sum() >= 8:
        C.append(correct(Bp[k], V[k, j], Bp[t], V[t, j])["left"])
        raw.append(V[t, j])
C, raw = np.abs(C), np.abs(raw)
rk, r0 = int((C >= abs(s["left"])).sum()) + 1, int((raw >= abs(V[t, 0])).sum()) + 1
out["rank"] = dict(before=r0, after=rk, of=len(C) + 1, max_after=float(C.max()), p95_after=float(np.percentile(C, 95)), max_before=float(raw.max()))
print(f"  rank among matched slopes: before {r0} of {len(raw) + 1} (largest other {raw.max():.0f} cm), after {rk} of {len(C) + 1} (largest other {C.max():.0f}, 95th percentile {np.percentile(C, 95):.0f})")
d = json.load(open(f"{lib.D}/dualband.json"))
bm = {f"{p['d1']}-{p['d2']}": Bp[i] for i, p in enumerate(P)}
kk = [z for z in d if z in bm and z != "20260726-20260819"]
q = correct(np.array([bm[z] for z in kk]), np.array([d[z]["patch"]["los_cm"] for z in kk]), Bp[t], 54.0)
out["twoband"] = q
print(f"  two-band patch, {len(kk)} earlier pairs {[(round(bm[z]), round(d[z]['patch']['los_cm'])) for z in kk]}: slope {100 * q['slope']:+.1f} +- {100 * q['se']:.1f} cm per 100 m, left {q['left']:+.1f} +- {q['err']:.1f} cm of +54")
lo, hi = V[t, 0] - s["part_ci"][1], V[t, 0] - s["part_ci"][0]
if lo < 15 and hi > 30:
    v = "CANNOT BE SEPARATED"
elif s["left"] >= 30 and rk / (len(C) + 1) <= 0.01:
    v = "THE MOVEMENT STANDS"
elif s["left"] < 15:
    v = "IN DOUBT"
else:
    v = "BETWEEN THE MARKS"
out["verdict"] = v
print(f"MARK: {v} (left {s['left']:+.1f} cm, baseline part alone leaves {lo:+.0f} to {hi:+.0f}, rank {rk} of {len(C) + 1} = {100 * rk / (len(C) + 1):.2f} %)")
json.dump(out, open(f"{wr.O}/base_test.json", "w"), indent=1, default=float)
