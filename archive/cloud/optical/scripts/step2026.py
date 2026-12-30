"""A3 (added afterwards): was the rock spur displaced by August 2026 once steady creep and sun season are allowed for?
Per patch and component: d = v*dt + b*(day-of-year difference) + s*[end scene in Aug 2026], robust (Huber) fit over same-orbit pairs with both scenes in
Aug-Sep. s = extra displacement by 12-24 Aug 2026. Compared with rock controls, and with the same step placed in earlier years."""
import os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, analyse


def huber(G, y, k=1.0):
    w = np.ones(len(y))
    for _ in range(30):
        W = np.sqrt(w); p = np.linalg.lstsq(G * W[:, None], y * W, rcond=None)[0]; r = y - G @ p; s = max(1.4826 * np.median(abs(r)), .05); w = np.minimum(1, k * s / np.maximum(abs(r), 1e-6))
    return p


def fit(q, year):
    """q: pairs of one patch, all ending no later than `year`; returns downslope step (m), its vector, and the pair count."""
    a, b = pd.to_datetime(q.a), pd.to_datetime(q.b); st = (b.dt.year == year).values.astype(float)
    if st.sum() < (6 if year == 2026 else 3) or (1 - st).sum() < (8 if year == 2026 else 3): return None
    G = np.c_[(b - a).dt.days / 365.25, (b.dt.dayofyear - a.dt.dayofyear) / 10., st]; return huber(G, q.e.values.astype(float)), huber(G, q.n.values.astype(float)), int(st.sum())


if __name__ == "__main__":
    d = pd.read_csv(f"{ol.DATA}/displacements.csv").dropna(subset=["e"]); d = d[(d.kind == "long") & d.a.str[5:7].isin(["08", "09"]) & d.b.str[5:7].isin(["08", "09"])]; out = []
    for y in (2023, 2024, 2025, 2026):
        q = d[d.b.str[:4].astype(int) <= y]; R = {}
        for p, g in q[(q.cls == "rock") | (q.patch == "rock")].groupby("patch"):
            f = fit(g, y)
            if f: asp = np.radians(281 if p == "rock" else analyse.ASP[p]); R[p] = (f[0][2], f[1][2], f[0][2] * np.sin(asp) + f[1][2] * np.cos(asp), f[0][0] * np.sin(asp) + f[1][0] * np.cos(asp), f[2])
        t = pd.DataFrame(R, index=["step_e", "step_n", "step_down", "rate_down", "pairs"]).T
        if "rock" not in t.index: print(y, "target not measurable"); continue
        c = t.drop("rock"); c = c[c.pairs >= t.pairs["rock"] / 2]; v = t.loc["rock"]; L = np.hypot(c.step_e, c.step_n); l = np.hypot(v.step_e, v.step_n)
        out.append(dict(year=y, pairs=int(v.pairs), step_e=v.step_e, step_n=v.step_n, step_down=v.step_down, n_ctl=len(c), down_rank=int((c.step_down > v.step_down).sum()) + 1, ctl_down_sd=1.4826 * (c.step_down - c.step_down.median()).abs().median(), ctl_down_p95=np.percentile(c.step_down, 95), length=l, length_rank=int((L > l).sum()) + 1, ctl_len_p95=np.percentile(L, 95), rate_down=v.rate_down))
    o = pd.DataFrame(out); o.to_csv(f"{ol.OUT}/optical_step_test_added.csv", index=False, float_format="%.3f"); print(o.round(2).to_string())
    # leave-one-scene-out range for the spur's 2026 step
    q = d[d.patch == "rock"]; full = fit(q, 2026); a0 = np.radians(281); dn = lambda f: f[0][2] * np.sin(a0) + f[1][2] * np.cos(a0); sc = sorted(set(q.a + q.orbit.astype(str)) | set(q.b + q.orbit.astype(str))); v = []
    for s in sc:
        f = fit(q[(q.a + q.orbit.astype(str) != s) & (q.b + q.orbit.astype(str) != s)], 2026)
        if f: v.append((dn(f), s))
    n = len(v); x = np.array([k[0] for k in v]); print("spur step", round(dn(full), 2), "leave-one-scene-out min/max", min(v), max(v), "jackknife SE", round(np.sqrt((n - 1) / n * ((x - x.mean()) ** 2).sum()), 2), "scenes", n)
    for k, g in q[q.b >= "2026"].groupby(["b", "orbit"]): f = fit(pd.concat([q[q.b < "2026"], g]).assign(), 2026); print(k, len(g), None if f is None else round(dn(f), 2))
