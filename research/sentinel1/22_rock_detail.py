"""EXPLORATORY test O3 (written 23 Dec 2026 20:1x, after O2 was seen): is the summed-correlation peak on the source rock real?
Chips 24 lines x 96 samples every 40 m. For each group of points the correlation surfaces are added and one peak is picked.
Null: the same chips paired wrongly on purpose (point k with point k+s, every s, pairs closer than 250 m left out). Exhaustive, no random draws.
Halves: the group cut in two by the median easting, then by the median elevation.
Then: S1 and NISAR line-of-sight values turned into motion along the slope with each satellite's own look vector (NISAR files read only).
Usage: 22_rock_detail.py track A:B [A:B ...]"""
import glob
import importlib
import sys

import numpy as np
from scipy import ndimage as ndi

import rule
from s1 import R

O = importlib.import_module("07_offsets")
NL, NS, RA, RR = 24, 96, 2, 2
HA, HR = 4 * RA, 14 * RR
T = rule.terrain()
tr = int(sys.argv[1])
near = ndi.uniform_filter(T["rgi"].astype("f8"), size=5)
W2 = np.outer(np.hanning(NL * RA), np.hanning(NS * RR))
FY, FX = np.fft.fftfreq(NL * RA)[:, None], np.fft.fftfreq(NS * RR)[None]


def cell(a, x, y):
    return a[((rule.N - y) // 80).astype(int), ((x - rule.W) // 80).astype(int)]


x, y = [v.ravel() for v in np.meshgrid(np.arange(rule.SRC[0] - 900, rule.SRC[0] + 900, 40.0), np.arange(rule.SRC[1] - 900, rule.SRC[1] + 900, 40.0))]
q = (cell(T["src"], x, y) >= .5) & (cell(T[f"vis{tr}"], x, y) >= .5)
x, y = x[q], y[q]
z = O.height(x, y)
ice, nr = cell(T["rgi"], x, y) >= .5, cell(near, x, y)
pm = np.load(R / "data/nisar/patch_mask.npz")
ci, ri = np.round((x - pm["x"][0]) / 5).astype(int), np.round((pm["y"][0] - y) / 5).astype(int)
wide = ndi.binary_dilation(pm["patch"], iterations=6)
ok = (ci >= 0) & (ri >= 0) & (ci < wide.shape[1]) & (ri < wide.shape[0])
inp = np.zeros(len(x), bool)
inp[ok] = wide[ri[ok], ci[ok]]
G = {"rock": ~ice, "rock, <10 % ice in 200 m": ~ice & (nr < .1), "NISAR patch (+30 m)": inp, "ice": ice}
print("points:", {k: int(v.sum()) for k, v in G.items()}, "NISAR patch cells on ice:", int((inp & ice).sum()))
P = np.stack(O.to_ecef.transform(x, y, z), -1)


def spec(c):
    a = np.log(np.abs(O.over(c, RA, RR)) + 1)
    a = (a - a.mean()) * W2
    return np.fft.fft2(a / np.sqrt((a**2).sum()))


def surf(X):
    c = np.fft.fftshift(np.fft.ifft2(X).real)
    i, j = c.shape[0] // 2, c.shape[1] // 2
    return c[i - HA:i + HA + 1, j - HR:j + HR + 1]


def peak(s, dr):
    i, j = np.unravel_index(np.argmax(s), s.shape)
    v = (s[i, j] - s.mean()) / s.std()
    if j in (0, s.shape[1] - 1):
        return np.nan, v, s[i, j]
    d = 0.5 * (s[i, j - 1] - s[i, j + 1]) / (s[i, j - 1] - 2 * s[i, j] + s[i, j + 1])
    return (j + d - HR) / RR * dr, v, s[i, j]


for pair in sys.argv[2:]:
    da, db = pair.split(":")
    (A, ma, ga), (B, mb, gb) = O.load(tr, da), O.load(tr, db)
    la, sa, _ = ga.rdr(P)
    lb, sb, _ = gb.rdr(P)
    # scene shift from the frozen map (plane + height trend is under a few cm here): use the median over good far rock
    f = rule.D / "offmap" / f"T{tr:03d}_{da}_{db}.npz"
    base = 0.0
    if f.exists():
        m = np.load(f)
        k = (T["dist"] > 1500) & (T["dist"] < 5000) & (T["rgi"] < .5) & (m["snr"] >= 5)
        base = float(np.nanmedian(m["rg"][k]))
    FA, FB = [], []
    for k in range(len(x)):
        ia, ja, ib, jb = (int(round(v[k])) for v in (la, sa, lb, sb))
        a, b = O.chip(A, ma, ga, ia, ja, NL, NS), O.chip(B, mb, gb, ib, jb, NL, NS)
        FA.append(spec(a))
        ph = np.exp(2j * np.pi * (FY * ((lb[k] - ib) - (la[k] - ia)) * RA + FX * ((sb[k] - jb) - (sa[k] - ja)) * RR))
        FB.append(spec(b) * ph)
    FA, FB = np.array(FA), np.array(FB)
    print(f"T{tr:03d} {pair}  scene shift removed {base:+.3f} m")
    for nm, g in G.items():
        k = np.where(g)[0]
        if len(k) < 8:
            continue

        def one(idx):
            r, v, p = peak(surf((FB[idx] * np.conj(FA[idx])).mean(0)), ga.dr)
            return r - base, v, p

        r, v, p = one(k)
        nul, nrg = [], []
        for s in range(1, len(k)):
            j = np.roll(k, s)
            far = np.hypot(x[k] - x[j], y[k] - y[j]) > 250
            if far.sum() < 0.6 * len(k):
                continue
            rr, vv, pp = peak(surf((FB[j[far]] * np.conj(FA[k[far]])).mean(0)) * np.sqrt(far.mean()), ga.dr)
            nul.append(pp)
        nul = np.array(nul)
        e, h = x[k] < np.median(x[k]), z[k] < np.median(z[k])
        hs = [one(k[i])[0] for i in (e, ~e, h, ~h)]
        pv = (np.sum(nul >= p) + 1) / (len(nul) + 1) if len(nul) else np.nan
        print(f"   {nm:26s} n {len(k):3d}  {r:+.3f} m  SNR {v:.1f}  peak {p:.4f}, wrong-pair peaks median {np.median(nul) if len(nul) else np.nan:.4f} max {nul.max() if len(nul) else np.nan:.4f}"
              f" (n {len(nul)}, p {pv:.3f})  halves W {hs[0]:+.2f} E {hs[1]:+.2f} low {hs[2]:+.2f} high {hs[3]:+.2f}", flush=True)

# look vectors, ground to satellite
o = np.load(glob.glob(str(R / "data/nisar/gunw/098_20260726_20260819_X05026*.npz"))[0])
i, j = np.argmin(abs(o["rg_y"] - rule.SRC[1])), np.argmin(abs(o["rg_x"] - rule.SRC[0]))
lx, ly = float(o["rg_losUnitVectorX"][0, i, j]), float(o["rg_losUnitVectorY"][0, i, j])
un = np.array([lx, ly, np.sqrt(1 - lx**2 - ly**2)])
u19 = np.array([0.55, -0.112, 0.828]) if tr == 19 else np.array([0.705, -0.131, 0.697])
gy, gx = np.gradient(ndi.gaussian_filter(T["h"].astype("f8"), 1.0), -80, 80)
for nm, g in G.items():
    if g.sum() < 3:
        continue
    a, b = cell(gx, x[g], y[g]).mean(), cell(gy, x[g], y[g]).mean()
    s = np.hypot(a, b)
    d = np.array([-a / s, -b / s, -s]) / np.sqrt(1 + s**2)
    print(f"{nm:26s} slope {np.degrees(np.arctan(s)):.0f} deg, facing {np.degrees(np.arctan2(d[0], d[1])) % 360:.0f}; range increase per metre along the slope: "
          f"S1 {-d @ u19:+.2f}, NISAR 098 {-d @ un:+.2f}; NISAR look {un.round(2)}")
