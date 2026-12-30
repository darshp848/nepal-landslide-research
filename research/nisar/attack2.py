"""R01 part 2: matched slopes in the 40 km window (two-band and GOFF), baseline / DEM / ionosphere terms. Rule: R01_range_attack.md."""
import csv
import json

import numpy as np
from pyproj import Transformer
from scipy import ndimage as ndi

import lib
import rule

LL = Transformer.from_crs(32645, 4326, always_xy=True)
C0 = 299792458.0
m = np.load(f"{lib.D}/patch_mask.npz")
patch, px, py = m["patch"], m["x"], m["y"]
res = {}


def bx(a, w):
    return ndi.uniform_filter(a.real, w) + 1j * ndi.uniform_filter(a.imag, w)


def field(d1, d2):
    p = [q for q in lib.pairs("098") if q["d1"] == d1 and q["d2"] == d2][-1]
    o = lib.load(p, wrapped=True)
    z1, z2 = np.load(f"{lib.D}/gslcb40/098_{d1}.npz"), np.load(f"{lib.D}/gslcb40/098_{d2}.npz")
    xb, yb = z1["x"], z1["y"]
    K = C0 / (4 * np.pi * (float(z1["fB"]) - float(z1["fA"]))) * 100
    w = bx(np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4)).astype("c8"), 3)
    ci = np.clip(np.round((xb - o["x20"][0]) / 20).astype(int), 0, len(o["x20"]) - 1)
    ri = np.clip(np.round((o["y20"][0] - yb) / 20).astype(int), 0, len(o["y20"]) - 1)
    pa = w[np.ix_(ri, ci)]
    b1, b2 = np.nan_to_num(z1["HH"]), np.nan_to_num(z2["HH"])
    D = b1 * np.conj(b2) * np.conj(pa / (np.abs(pa) + 1e-12))
    return o, xb, yb, K, D, np.abs(b1) ** 2, np.abs(b2) ** 2


for d1, d2 in (("20260726", "20260819"), ("20260714", "20260726"), ("20260702", "20260714")):
    o, xb, yb, K, D, P1, P2 = field(d1, d2)
    T = rule.terrain("098", o["file"])
    # patch on the B grid
    f8 = ndi.uniform_filter1d(patch.astype("f4"), 8, axis=1)
    pc = np.round((xb - px[0]) / 5).astype(int)
    pr = np.round((py[0] - yb) / 5).astype(int)
    c_ok, r_ok = np.where((pc >= 0) & (pc < len(px)))[0], np.where((pr >= 0) & (pr < len(py)))[0]
    pB = np.zeros(D.shape, bool)
    pB[np.ix_(r_ok, c_ok)] = f8[np.ix_(pr[r_ok], pc[c_ok])] > 0.5
    rr, cc = np.where(pB)
    ti = np.clip(np.round((o["y80"][0] - yb) / 80).astype(int), 0, 499)
    tj = np.clip(np.round((xb - o["x80"][0]) / 80).astype(int), 0, 499)

    def attr(R, C):
        i, j = ti[R], tj[C]
        gx, gy = T["gx"][i, j].mean(), T["gy"][i, j].mean()
        s = D[R, C].sum()
        return dict(slope=float(np.median(T["slope"][i, j])), aspect=float(np.degrees(np.arctan2(-gx, -gy)) % 360), elev=float(T["h"][i, j].mean()),
                    vis=float(((T["lay"][i, j] + T["sha"][i, j]) < 0.5).mean()), rgi=float(T["rgi"][i, j].mean()),
                    coh=float(np.abs(s) / np.sqrt(P1[R, C].sum() * P2[R, C].sum() + 1e-20)), ph=float(np.angle(s)))

    a0 = attr(rr, cc)
    print(f"\n{d1}-{d2} patch: {({k: round(v, 2) for k, v in a0.items()})}")
    cand = []
    for dr in range(-4000, 4001, 80):
        for dc in range(-500, 501, 10):
            R, C = rr + dr, cc + dc
            if R.min() < 0 or C.min() < 0 or R.max() >= D.shape[0] or C.max() >= D.shape[1]:
                continue
            if abs(dr) * 5 < 1500 and abs(dc) * 40 < 1800:  # at least 1 km clear of scar and path
                continue
            a = attr(R, C)
            if a["vis"] >= 0.9 and a["coh"] >= 0.30:
                cand.append((dr, dc, a))
    for tier, (dz, ds) in enumerate(((700, 8), (1000, 8), (1000, 12))):
        pick = []
        for dr, dc, a in cand:
            if abs(a["slope"] - a0["slope"]) > ds or abs((a["aspect"] - a0["aspect"] + 180) % 360 - 180) > 45 or abs(a["elev"] - a0["elev"]) > dz or a["rgi"] >= 0.2:
                continue
            if any(abs(dr - q[0]) * 5 < 520 and abs(dc - q[1]) * 40 < 640 for q in pick):
                continue
            pick.append((dr, dc, a))
        print(f"  tier {tier}: elevation +-{dz} m, slope +-{ds} deg -> {len(pick)} matched non-overlapping slopes")
        if len(pick) >= 30:
            break
    ph = np.array([a["ph"] for *_, a in pick])
    bias = np.angle(np.exp(1j * ph).mean())
    v = np.angle(np.exp(1j * (ph - bias))) * K
    s0 = float(np.angle(np.exp(1j * (a0["ph"] - bias))) * K)
    print(f"  two-band: scar patch {s0:+.1f} cm | matched n={len(v)} robust sd {1.4826 * np.median(np.abs(v - np.median(v))):.1f}, std {v.std():.1f}, "
          f"largest |value| {np.abs(v).max():.1f} | slopes >= scar: {(np.abs(v) >= abs(s0)).sum()} -> p <= {((np.abs(v) >= abs(s0)).sum() + 1) / (len(v) + 1):.3f}")
    r = dict(patch_cm=s0, n=len(v), sd=float(1.4826 * np.median(np.abs(v - np.median(v)))), std=float(v.std()), max=float(np.abs(v).max()),
             n_ge=int((np.abs(v) >= abs(s0)).sum()), tier=tier, coh_patch=a0["coh"], coh_match=float(np.median([a["coh"] for *_, a in pick])))
    # GOFF on the same footprints
    z = np.load(f"{lib.D}/goff/098_{d1}_{d2}_X05026.npz")
    gi = np.clip(np.round((z["y80"][0] - yb) / 80).astype(int), 0, 499)
    gj = np.clip(np.round((xb - z["x80"][0]) / 80).astype(int), 0, 499)
    for la in ("layer1", "layer2", "layer3"):
        for comp in ("slantRangeOffset", "alongTrackOffset"):
            G = z[f"{la}_{comp}"] * 100
            G = np.where(np.abs(G) < 3000, G, np.nan)
            med = lambda R, C: np.nanmedian(G[gi[R], gj[C]])
            w = np.array([med(rr + dr, cc + dc) for dr, dc, _ in pick])
            w = w[np.isfinite(w)]
            q = float(med(rr, cc) - np.median(w))
            sd = 1.4826 * np.median(np.abs(w - np.median(w)))
            print(f"  GOFF {la} {comp[:5]}: patch {q:+.1f} cm, matched sd {sd:.1f}, max {np.abs(w - np.median(w)).max():.1f}, n {len(w)}, slopes >= patch {(np.abs(w - np.median(w)) >= abs(q)).sum()}")
            r[f"goff_{la}_{comp[:5]}"] = [q, float(sd), float(np.abs(w - np.median(w)).max()), int((np.abs(w - np.median(w)) >= abs(q)).sum())]
    # error terms
    ii, jj = np.argmin(abs(o["rg_y"] - lib.SY)), np.argmin(abs(o["rg_x"] - lib.SX))
    bp, inc = float(o["rg_perpendicularBaseline"][0, ii, jj]), float(o["rg_incidenceAngle"][0, ii, jj])
    rho = 747e3 / np.cos(np.radians(33.5))
    io = o["ionospherePhaseScreen"]
    si, sj = np.where(lib.source_mask(o["x80"], o["y80"]))
    loc = np.array([np.nanmedian(io[ti[rr + dr], tj[cc + dc]]) for dr, dc, _ in pick])
    dio = float(np.nanmedian(io[si, sj]) - np.nanmedian(loc))
    lam = float(o["wavelength"]) * 100
    r.update(bperp_m=bp, dem100_cm=100 * bp * 100 / (rho * np.sin(np.radians(inc))), iono_rad=dio, iono_range_cm=dio * lam / 4 / np.pi, iono_twoband_cm=float(dio * (1239 / 1293.5 - 1) * K))
    print(f"  B_perp {bp:+.1f} m -> 100 m DEM error gives {r['dem100_cm']:+.2f} cm; ionosphere screen scar minus matched {dio:+.2f} rad = {r['iono_range_cm']:+.2f} cm single band, "
          f"{r['iono_twoband_cm']:+.2f} cm in the two-band value")
    res[f"{d1}-{d2}"] = r
    if d1 == "20260726":
        with open(f"{lib.D}/r01_matched_slopes.csv", "w", newline="") as fo:
            w_ = csv.writer(fo)
            w_.writerow(["lon", "lat", "two_band_cm", "coherence", "slope", "aspect", "elev"])
            for (dr, dc, a), val in zip(pick, v):
                lon, lat = LL.transform(xb[int(np.median(cc + dc))], yb[int(np.median(rr + dr))])
                w_.writerow([round(lon, 5), round(lat, 5), round(float(val), 1), round(a["coh"], 2), round(a["slope"], 1), round(a["aspect"]), round(a["elev"])])
json.dump(res, open(f"{lib.D}/r01_matched.json", "w"), indent=1)

# patch phase against signed baseline over all consecutive pairs
H = json.load(open(f"{lib.D}/patch_history_consecutive.json"))
print("\npatch phase and signed baseline")
pts = []
for q in H:
    if "cm" not in q:
        continue
    pp = [p for p in lib.pairs("098") if p["d1"] == q["d1"] and p["d2"] == q["d2"]]
    if not pp:
        continue
    z = np.load(pp[-1]["file"])
    b = float(z["rg_perpendicularBaseline"][0, np.argmin(abs(z["rg_y"] - lib.SY)), np.argmin(abs(z["rg_x"] - lib.SX))])
    print(f"  {q['d1']}-{q['d2']} B_perp {b:+7.1f} m  patch {q['cm']:+.2f} +- {q['sd_cm']:.2f} cm (wrapped), coherence {q['patch_coh_full']:.2f}")
    if q["patch_coh_full"] > 0.3 and q["d2"] <= "20260714":
        pts.append((b, q["cm"], q["sd_cm"]))
pts = np.array(pts)
A = np.stack([pts[:, 0], np.ones(len(pts))], 1) / pts[:, 2:3]
co, *_ = np.linalg.lstsq(A, pts[:, 1] / pts[:, 2], rcond=None)
cv = np.linalg.inv(A.T @ A)
print(f"  coherent pairs before 14 Jul (n={len(pts)}): slope {co[0] * 100:+.2f} +- {cv[0, 0] ** .5 * 100:.2f} cm per 100 m of baseline, offset {co[1]:+.2f} +- {cv[1, 1] ** .5:.2f} cm")
