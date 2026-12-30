"""R03: equal-freedom comparison, the published box, and the published zero. Rule: data/nisar/rules/R03_equal_freedom.md."""
import json

import geopandas as gpd
import numpy as np
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi

import lib
import rule

C0 = 299792458.0
TO = Transformer.from_crs(4326, 32645, always_xy=True)
SIZE, NC = 0.083, int(round(0.083e6 / 800))  # patch size, cells of 40 x 20 m
E8 = np.ones((3, 3))
out = {}


def gunw(d1):
    p = [q for q in lib.pairs("098") if q["d1"] == d1][-1]
    return p, lib.load(p, wrapped=True)


pm, o = gunw("20260726")
pj, oj = gunw("20260714")
z1, z2 = (np.load(f"{lib.D}/gslcb40/098_{d}.npz") for d in ("20260726", "20260819"))
xb, yb = z1["x"], z1["y"]
K = C0 / (4 * np.pi * (float(z1["fB"]) - float(z1["fA"]))) * 100
ci = np.clip(np.round((xb - o["x20"][0]) / 20).astype(int), 0, len(o["x20"]) - 1)
ri = np.clip(np.round((o["y20"][0] - yb) / 20).astype(int), 0, len(o["y20"]) - 1)
w = np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4)).astype("c8")
w = ndi.uniform_filter(w.real, 3) + 1j * ndi.uniform_filter(w.imag, 3)
pa = w[np.ix_(ri, ci)]
b1, b2 = np.nan_to_num(z1["HH"]), np.nan_to_num(z2["HH"])
D = b1 * np.conj(b2) * np.conj(pa / (np.abs(pa) + 1e-12))
r4 = lambda a: a[:a.shape[0] // 4 * 4].reshape(-1, 4, a.shape[1]).sum(1)
D, P1, P2 = r4(D), r4(np.abs(b1) ** 2), r4(np.abs(b2) ** 2)
x, y = xb, yb[:len(yb) // 4 * 4].reshape(-1, 4).mean(1)
shp = D.shape
X, Y = np.meshgrid(x, y)
i80, j80 = np.clip(np.round((o["y80"][0] - y) / 80).astype(int), 0, 499), np.clip(np.round((x - o["x80"][0]) / 80).astype(int), 0, 499)
T = rule.terrain("098", pm["file"])
at = lambda k: T[k][np.ix_(i80, j80)]
slope, gx, gy, hh, vis, rgi = at("slope"), at("gx"), at("gy"), at("h"), at("lay") + at("sha") < 0.5, at("rgi").astype(bool)


def coh(oo):
    c = oo["coh20_u1"].astype("f4") / 250
    c = 0.5 * (c + np.roll(c, -1, 1))
    return c[np.ix_(np.clip(np.round((oo["y20"][0] - y) / 20).astype(int), 0, c.shape[0] - 1), np.clip(np.round((x - 10 - oo["x20"][0]) / 20).astype(int), 0, c.shape[1] - 1))]


cj, cm = coh(oj), coh(o)
z = np.load(f"{lib.D}/goff/098_20260726_20260819_X05026.npz")
G2, G3 = (np.where(np.abs(z[f"{la}_slantRangeOffset"]) < 30, z[f"{la}_slantRangeOffset"], np.nan) * 100 for la in ("layer2", "layer3"))
Gm = 0.5 * (G2 + G3)
G = Gm[np.ix_(i80, j80)]
tr = from_origin(x[0] - 20, y[0] + 10, 40, 20)
g = gpd.read_file(lib.SRC).to_crs(32645)
SC = ~geometry_mask(g[g.zone == "scar"].geometry, shp, tr)
near = ~geometry_mask(g[g.zone.isin(["scar", "path"])].geometry.buffer(1000), shp, tr)
bx, by = TO.transform([85.5245, 85.5400, 85.5400, 85.5245], [28.2847, 28.2847, 28.2970, 28.2970])
BOX = (X >= min(bx)) & (X <= max(bx)) & (Y >= min(by)) & (Y <= max(by))
f2 = lambda a, s: (ndi.uniform_filter(a.real.astype("f8"), s) + 1j * ndi.uniform_filter(a.imag.astype("f8"), s)) if np.iscomplexobj(a) else ndi.uniform_filter(a.astype("f8"), s)
WIN = (15, 7)


def maps(allow):
    """Moving-window two-band sums over allowed cells only."""
    a = allow.astype("f8")
    s = f2(D * a, WIN)
    q = np.abs(s) / np.sqrt(f2(P1 * a, WIN) * f2(P2 * a, WIN) + 1e-20)
    return np.angle(s), q, f2(allow, WIN)


def pick(c, ok):
    """Connected piece of NC cells with the highest coherence (cut found by bisection)."""
    if ok.sum() < NC:
        return None
    lo, hi, best = 0.0, 1.0, None
    for _ in range(14):
        t = 0.5 * (lo + hi)
        m = ok & (c > t)
        lab, n = ndi.label(ndi.binary_dilation(m, E8), E8)
        s = ndi.sum(m, lab, range(1, n + 1)) if n else [0]
        if max(s) >= NC:
            lo, best = t, m & (lab == int(np.argmax(s)) + 1)
        else:
            hi = t
    return best


def score(M, r0, c0, allow, mp, bias):
    """M: small outline template placed at (r0, c0)."""
    sl = (slice(r0, r0 + M.shape[0]), slice(c0, c0 + M.shape[1]))
    ok = M & allow[sl]
    r = dict(usable_km2=float(ok.sum() * 8e-4), outline_km2=float(M.sum() * 8e-4))
    d, p1, p2, gg = D[sl], P1[sl], P2[sl], G[sl]
    for nm, c in (("M1", cj[sl]), ("M2", cm[sl])):
        q = pick(c, ok)
        if q is None:
            continue
        s = d[q].sum()
        k = float(abs(s) / np.sqrt(p1[q].sum() * p2[q].sum() + 1e-20))
        r[nm + "_coh"], r[nm + "_km2"] = k, float(q.sum() * 8e-4)
        r[nm] = float(np.angle(s * np.exp(-1j * bias)) * K) if k >= 0.30 else None
        if nm == "M1":
            r["M4"] = float(np.nanmedian(gg[q])) if np.isfinite(gg[q]).any() else None
            r["_patch"] = q
    ph, q, fr = (m[sl] for m in mp)
    ins = ndi.uniform_filter(M.astype("f8"), WIN, mode="constant") >= 0.8
    k = ins & M & (fr >= 0.9 * 0.8) & (q >= 0.30)
    r["M3_windows"] = int(k.sum())
    r["M3"] = float(np.abs(np.angle(np.exp(1j * (ph[k] - bias)))).max() * K) if k.any() else None
    gm = ndi.generic_filter(np.where(ok, gg, np.nan)[::4, ::2], np.nanmedian, size=(3, 4), mode="constant", cval=np.nan) if ok.any() else None
    cnt = ndi.uniform_filter(ok[::4, ::2].astype("f8"), (3, 4), mode="constant")
    k = cnt >= 0.75
    r["_gwin"] = gm[k & np.isfinite(gm)] if gm is not None else np.array([])
    return r


def attrs(M, r0, c0, allow):
    sl = (slice(r0, r0 + M.shape[0]), slice(c0, c0 + M.shape[1]))
    v = M & vis[sl]
    if v.sum() < 50:
        return None
    return float(np.median(slope[sl][v])), float(np.degrees(np.arctan2(-gx[sl][v].mean(), -gy[sl][v].mean())) % 360), float(hh[sl][v].mean()), float((M & allow[sl]).sum() * 8e-4)


def crop(m):
    r, c = np.where(m)
    return m[r.min():r.max() + 1, c.min():c.max() + 1], r.min(), c.min()


def controls(M, r0, c0, allow):
    a0 = attrs(M, r0, c0, allow)
    cand = []
    for r in range(r0 % 10, shp[0] - M.shape[0], 10):
        for c in range(c0 % 5, shp[1] - M.shape[1], 5):
            if (near[r:r + M.shape[0], c:c + M.shape[1]] & M).any():
                continue
            a = attrs(M, r, c, allow)
            if a and a[3] >= SIZE:
                cand.append((r, c, a))
    for tier, (dz, ds) in enumerate(((700, 8), (1000, 8), (1000, 12))):
        k = []
        for r, c, a in cand:
            if abs(a[0] - a0[0]) > ds or abs((a[1] - a0[1] + 180) % 360 - 180) > 45 or abs(a[2] - a0[2]) > dz:
                continue
            if any(abs(r - q[0]) < M.shape[0] and abs(c - q[1]) < M.shape[1] for q in k):
                continue
            k.append((r, c, a))
        if len(k) >= 30:
            break
    return a0, k, tier


def rank(name, v0, vs, extra=""):
    vs = np.array([v for v in vs if v is not None and np.isfinite(v)])
    if v0 is None or not len(vs):
        print(f"    {name}: scar value {v0}, controls {len(vs)}")
        return None
    ge = int((np.abs(vs) >= abs(v0)).sum())
    print(f"    {name}: {v0:+.1f} cm, rank {ge + 1} of {len(vs) + 1}; controls sd {1.4826 * np.median(np.abs(vs - np.median(vs))):.1f}, 95th percentile |v| {np.percentile(np.abs(vs), 95):.1f}, "
          f"largest {np.abs(vs).max():.1f} {extra}")
    return dict(value=v0, rank=ge + 1, n=len(vs), p95=float(np.percentile(np.abs(vs), 95)), max=float(np.abs(vs).max()))


def run(title, outline, allow):
    M, r0, c0 = crop(outline)
    mp = maps(allow)
    a0, cs, tier = controls(M, r0, c0, allow)
    # common phase bias: circular mean of off-glacier visible windows of the controls' surroundings
    k = (mp[1] >= 0.4) & (mp[2] >= 0.9) & ~rgi & ~near
    bias = float(np.angle(np.exp(1j * mp[0][k]).mean()))
    s0 = score(M, r0, c0, allow, mp, bias)
    S = [score(M, r, c, allow, mp, bias) for r, c, _ in cs]
    gb = np.nanmedian([s["M4"] for s in S if s.get("M4") is not None])
    for s in [s0] + S:
        s["M4"] = s["M4"] - gb if s.get("M4") is not None else None
        s["M5"] = float(np.abs(s["_gwin"] - gb).max()) if len(s["_gwin"]) else None
    ua = np.array([s["usable_km2"] for s in S])
    print(f"\n{title}\n  outline {s0['outline_km2']:.2f} km2, slope {a0[0]:.0f}, aspect {a0[1]:.0f}, elevation {a0[2]:.0f} m; usable {s0['usable_km2']:.3f} km2; controls {len(S)} (tier {tier}), usable median {np.median(ua):.2f}, "
          f"range {ua.min():.2f}-{ua.max():.2f} km2, with no more usable area than the target {(ua <= s0['usable_km2']).sum()}")
    print(f"    M1 patch coherence target {s0.get('M1_coh', np.nan):.2f}, controls median {np.nanmedian([s.get('M1_coh', np.nan) for s in S]):.2f}; dropped for coherence < 0.30: M1 {sum(s.get('M1') is None for s in S)}, "
          f"M2 {sum(s.get('M2') is None for s in S)}, M3 {sum(s.get('M3') is None for s in S)}")
    r = dict(n_controls=len(S), tier=tier, usable=s0["usable_km2"], usable_ctl=[float(np.median(ua)), float(ua.min()), float(ua.max())])
    for m, nm in (("M1", "M1 most coherent piece (July), two-band"), ("M2", "M2 most coherent piece (Aug), two-band"), ("M3", "M3 largest window, two-band"), ("M4", "M4 most coherent piece, GOFF"), ("M5", "M5 largest window, GOFF")):
        r[m] = rank(nm, s0.get(m), [s.get(m) for s in S])
    mv = []
    for d in (200, 350, 500):
        for az in range(0, 360, 45):
            r1, c1 = r0 - int(round(d * np.cos(np.radians(az)) / 20)), c0 + int(round(d * np.sin(np.radians(az)) / 40))
            s = score(M, r1, c1, allow, mp, bias)
            q = s.get("_patch")
            ov = float(SC[r1:r1 + M.shape[0], c1:c1 + M.shape[1]][q].mean()) if q is not None else np.nan
            mv.append((d, az, s["usable_km2"], s.get("M1"), s.get("M3"), ov))
    c1, c3 = ([abs(s[m]) for s in S if s.get(m) is not None] for m in ("M1", "M3"))
    r["moved"] = mv
    for d in (200, 350, 500):
        q = [v for v in mv if v[0] == d]
        a1, a3 = [v for v in q if v[3] is not None], [v for v in q if v[4] is not None]
        print(f"    outline moved {d} m: M1 above every control in {sum(abs(v[3]) > max(c1) for v in a1)} of {len(a1)} scored places (of 8), M3 in {sum(v[4] > max(c3) for v in a3)} of {len(a3)}; "
              f"M1 values {[int(round(v[3])) for v in a1]}, share of the picked piece inside the scar {[round(v[5], 1) for v in a1]}")
    if s0.get("_patch") is not None:
        m = np.load(f"{lib.D}/patch_mask.npz")
        cc, rr = np.clip(np.round((X[r0:r0 + M.shape[0], c0:c0 + M.shape[1]] - m["x"][0]) / 5).astype(int), 0, 1199), np.clip(np.round((m["y"][0] - Y[r0:r0 + M.shape[0], c0:c0 + M.shape[1]]) / 5).astype(int), 0, 1199)
        print(f"    overlap of this automatic piece with the original patch: {m['patch'][rr, cc][s0['_patch']].mean():.2f}")
    return r


out["scar_offglacier"] = run("A(i) scar outline, glacier cells removed", SC, vis & ~rgi)
out["scar_all"] = run("A(ii) scar outline, no glacier rule", SC, vis)
out["box_offglacier"] = run("B published box, glacier cells removed", BOX, vis & ~rgi)
out["box_all"] = run("B published box, no glacier rule", BOX, vis)

print("\nB published box, GOFF layer 2 slant range (cm, relative to off-glacier ground outside the scar in the 40 km window)")
X8, Y8 = np.meshgrid(o["x80"], o["y80"])
b8 = (X8 >= min(bx)) & (X8 <= max(bx)) & (Y8 >= min(by)) & (Y8 <= max(by))
s8, r8, snr = lib.source_mask(o["x80"], o["y80"]), T["rgi"].astype(bool), z["layer2_snr"]
v = np.isfinite(G2) & (snr >= 5) & (np.abs(G2) < 1000)
g2 = np.where(v, G2 - np.nanmedian(G2[v & ~r8]), np.nan)
for nm, q in (("whole box", b8), ("in the scar", b8 & s8), ("outside the scar, off glacier", b8 & ~s8 & ~r8), ("outside the scar, on glacier", b8 & ~s8 & r8), ("scar, off glacier", s8 & ~r8), ("scar, on glacier", s8 & r8)):
    k = q & v
    print(f"    {nm:32s} {q.sum() * .0064:.2f} km2, valid cells {k.sum()} of {q.sum()}: median {np.nanmedian(g2[k]):+.0f} cm")
    out["g2 " + nm] = [float(q.sum() * .0064), int(k.sum()), float(np.nanmedian(g2[k]))]
rr, cc = np.where(b8)
h0, w0 = rr.max() - rr.min() + 1, cc.max() - cc.min() + 1
val = abs(np.nanmedian(g2[b8 & v]))
sx, sy = TO.transform([85.500, 85.565], [28.265, 28.318])
R6 = (X8 >= sx[0]) & (X8 <= sx[1]) & (Y8 >= sy[0]) & (Y8 <= sy[1])
vis8 = T["lay"] + T["sha"] < 0.5
for nm, area, need, notb in (("(a) his 6 km reference box, glaciers included, overlapping draws", R6, v, False), ("(b) whole 40 km window, off glacier only, visible, slope >= 25", np.ones(R6.shape, bool), v & ~r8 & vis8 & (T["slope"] >= 25), True),
                             ("(c) whole 40 km window, on glacier only", np.ones(R6.shape, bool), v & r8, True)):
    q = []
    st = 1 if not notb else max(h0, w0)
    for i in range(0, 500 - h0, st):
        for j in range(0, 500 - w0, st):
            sl = (slice(i, i + h0), slice(j, j + w0))
            if not area[sl].all() or (notb and (np.hypot(X8[sl] - lib.SX, Y8[sl] - lib.SY) < 2500).any()):
                continue
            k = need[sl]
            if k.sum() < 60:
                continue
            q.append(abs(np.nanmedian(g2[sl][k])))
    q = np.array(q)
    pc = 100 * (q < val).mean() if len(q) else np.nan
    print(f"    box |median| {val:.0f} cm against {nm}: {len(q)} boxes, median {np.median(q):.0f}, 95th percentile {np.percentile(q, 95):.0f}, the box is at percentile {pc:.1f}")
    out["pct " + nm[:3]] = [len(q), float(np.median(q)), float(np.percentile(q, 95)), float(pc)]

print("\nC the published zero: product layers in the original patch, 26 Jul-19 Aug")
m = np.load(f"{lib.D}/patch_mask.npz")
fr = np.zeros((500, 500))
pr, pc = np.where(m["patch"])
np.add.at(fr, (np.round((o["y80"][0] - m["y"][pr]) / 80).astype(int), np.round((m["x"][pc] - o["x80"][0]) / 80).astype(int)), 25 / 6400)
p8 = fr >= 0.5
f20 = np.zeros(o["wrapped_i2"].shape)
np.add.at(f20, (np.round((o["y20"][0] - m["y"][pr]) / 20).astype(int), np.round((m["x"][pc] - o["x20"][0]) / 20).astype(int)), 25 / 400)
p20 = f20 >= 0.5
CM = float(o["wavelength"]) * 100 / 4 / np.pi
for crid in ("P05023", "X05026"):
    q = [k for k in lib.pairs("098", crid=(crid,)) if k["d1"] == "20260726"]
    if not q:
        continue
    oo = lib.load(q[0], wrapped=True)
    U, Kc, co = oo["unwrappedPhase"], oo["connectedComponents"], oo["coherenceMagnitude"]
    d = np.hypot(X8 - X8[p8].mean(), Y8 - Y8[p8].mean())
    okr = np.isfinite(U) & (co >= 0.35) & (T["lay"] + T["sha"] < 0.5) & (U != 0)
    r1, r2 = (d > 500) & (d < 1500) & okr & ~r8, (d > 3000) & (d < 5000) & okr
    ww = np.where(oo["wrapped_i2"] == -32768, 0, np.exp(1j * oo["wrapped_i2"] / 1e4))
    k20 = lambda q: np.kron(q, np.ones((4, 4), bool))
    zp, zr = ww[p20].mean(), ww[k20(r1)].mean()
    u = U[p8]
    dw = np.angle(zp * np.conj(zr))
    du1, du2 = np.nanmedian(u) - np.median(U[r1]), np.nanmedian(u) - np.median(U[r2])
    print(f"  {crid}: patch cells {p8.sum()} (80 m), finite {np.isfinite(u).sum()}, labels {dict(zip(*(a.tolist() for a in np.unique(Kc[p8], return_counts=True))))}, coherence {np.nanmedian(co[p8]):.2f}; "
          f"ring labels {dict(zip(*(a.tolist() for a in np.unique(Kc[r1], return_counts=True))))}")
    print(f"    unwrapped minus 0.5-1.5 km ring {du1:+.2f} rad = {du1 * CM:+.1f} cm; minus 3-5 km ring {du2 * CM:+.1f} cm; spread in patch 10-90 % {np.nanpercentile(u, 10) * CM:+.1f} to {np.nanpercentile(u, 90) * CM:+.1f}")
    print(f"    wrapped minus ring {dw:+.2f} rad = {dw * CM:+.1f} cm, concentration {abs(zp):.2f}; unwrapped minus wrapped = {(du1 - dw) / 2 / np.pi:+.2f} cycles")
    e = ndi.binary_dilation(p20, E8, iterations=3) & ~p20
    gr = np.abs(np.angle(ww[1:] * np.conj(ww[:-1])))
    band = (ndi.binary_dilation(p20, E8, iterations=3))[1:]
    print(f"    neighbouring 20 m cells in and just around the patch differing by more than 2 rad: {(gr[band] > 2).mean():.2f} (whole window off glacier {(gr[k20(okr & ~r8)[1:]] > 2).mean():.2f})")
    out["C " + crid] = dict(du1_cm=float(du1 * CM), du2_cm=float(du2 * CM), dw_cm=float(dw * CM), cycles=float((du1 - dw) / 2 / np.pi), steep=float((gr[band] > 2).mean()))
json.dump(out, open(f"{lib.D}/r03.json", "w"), indent=1, default=float)
