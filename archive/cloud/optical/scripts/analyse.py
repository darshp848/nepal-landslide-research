"""T2-T5 statistics from pairs.jsonl (rules in optical_test_plan.md)."""
import json, os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from zones import ZONES
C = json.load(open(f"{ol.DATA}/controls_s2.json")); ASP = {c["id"]: c["aspect"] for k in C for c in C[k]}; Z = list(ZONES)


def table():
    rows = []
    for l in open(f"{ol.DATA}/pairs.jsonl"):
        r = json.loads(l)
        if "z" not in r or "2016-08-31" in (r["a"], r["b"]): continue
        gap = (pd.Timestamp(r["b"]) - pd.Timestamp(r["a"])).days
        for k, v in r["z"].items(): rows.append((r["a"], r["b"], int(r["fa"][-7:-4]), gap, r["kind"], k, "zone" if k in ZONES else ("rock" if k[0] == "R" else "ice"), v[0], v[1], v[2], v[3]))
    d = pd.DataFrame(rows, columns=["a", "b", "orbit", "gap", "kind", "patch", "cls", "e", "n", "valid", "corr"]); d["len"] = np.hypot(d.e.astype(float), d.n.astype(float)); return d


def pack(d, ids, cls, rate):
    """Median vector per patch over the given pairs, controls first filtered to those seen in at least half of the pairs the target has."""
    q = d.dropna(subset=["e"]).copy(); f = 365.25 / q.gap if rate else 1.; q["ue"], q["un"] = q.e * f, q.n * f
    g = q.groupby("patch")[["ue", "un"]].median(); g["pairs"] = q.groupby("patch").size(); c = q[q.cls == cls].patch.unique(); return g, c


def test(d, target, cls, rate, need_dir, lab):
    t = d[(d.patch == target)].dropna(subset=["e"]); keys = set(zip(t.a, t.b, t.orbit)); q = d[[k in keys for k in zip(d.a, d.b, d.orbit)]]
    if not len(t): return dict(test=lab, target=target, pairs=0)
    g, c = pack(q, None, cls, rate); need = max(1, len(t) / 2); c = [k for k in c if g.pairs[k] >= need]; L = np.hypot(g.ue, g.un); v = g.loc[target]; az = np.degrees(np.arctan2(v.ue, v.un)) % 360; off = abs((az - 281 + 180) % 360 - 180)
    r = dict(test=lab, target=target, pairs=len(t), e=v.ue, n=v.un, length=L[target], azimuth=az, off_downslope=off, n_controls=len(c))
    if len(c) >= 5:
        w = L[c]; r.update(ctl_median=w.median(), ctl_p95=np.percentile(w, 95), ctl_max=w.max(), rank=int((w > L[target]).sum()) + 1, noise_e=1.4826 * (g.ue[c] - g.ue[c].median()).abs().median(), noise_n=1.4826 * (g.un[c] - g.un[c].median()).abs().median())
        r["claimed"] = bool(len(c) >= 20 and r["rank"] == 1 and L[target] > r["ctl_p95"] and (off <= 60 or not need_dir))
    return r


if __name__ == "__main__":
    d = table(); d.to_csv(f"{ol.DATA}/displacements.csv", index=False); print(len(d), d.groupby("kind").apply(lambda q: len(q[["a", "b", "orbit"]].drop_duplicates())).to_dict())
    pd.set_option("display.width", 250); R = []
    key = d[(d.a == "2026-08-12") & (d.b == "2026-08-24")]
    for z, c, nd in (("rock", "rock", True), ("ice_front", "ice", False), ("ice_above", "ice", False), ("apron", "ice", False), ("gully", "rock", True)): R.append(test(key, z, c, False, nd, "T2 12-24 Aug 2026, m"))
    lo = d[d.kind == "long"]
    for lab, q in (("T3/T4 pairs ending by Aug 2025, m/yr", lo[lo.b <= "2025-08-31"]), ("pairs ending Sep-Nov 2025, m/yr", lo[(lo.b > "2025-08-31") & (lo.b < "2026")]), ("T3/T4 pairs ending Jul-Aug 2026, m/yr", lo[lo.b >= "2026-07"])):
        for z, c, nd in (("rock", "rock", True), ("ice_front", "ice", False), ("ice_above", "ice", False)): R.append(test(q, z, c, True, nd, lab))
    T = pd.DataFrame(R); T.to_csv(f"{ol.OUT}/optical_motion_tests.csv", index=False, float_format="%.3f"); print(T.round(2).to_string())
    # T5 detection limit from rock controls
    s = d[(d.kind != "long") & (d.cls == "rock")].dropna(subset=["e"]); out = []; rng = np.random.default_rng(0)
    for G, t in ((5, 1), (10, 1), (12, 0), (15, 1), (30, 5)):
        q = s[(s.gap - G).abs() <= t] if G != 12 else s[(s.a == "2026-08-12") & (s.b == "2026-08-24")]; prs = q.groupby(["a", "b", "orbit"]); P = [x for _, x in prs if len(x) >= 20]
        if not P: continue
        def lim(P):
            q = pd.concat(P); T_ = np.percentile(q["len"], 95); a = np.radians(q.patch.map(ASP).values); e, n = q.e.values.astype(float), q.n.values.astype(float)
            for D in np.arange(0, 30, .05):
                if (np.hypot(e + D * np.sin(a), n + D * np.cos(a)) > T_).mean() >= .8: return np.median(q["len"]), T_, D
            return np.median(q["len"]), T_, np.nan
        m, T_, D = lim(P); bs = np.array([lim([P[i] for i in rng.integers(0, len(P), len(P))]) for _ in range(60)]) if len(P) > 3 else np.full((1, 3), np.nan); per = [np.percentile(x["len"], 95) for x in P]
        out.append(dict(gap_days=G, pairs=len(P), summers=len({x.a.iloc[0][:4] for x in P}), median_noise_m=m, alarm_threshold_m=T_, smallest_detectable_m=D, lo=np.nanpercentile(bs[:, 2], 2.5), hi=np.nanpercentile(bs[:, 2], 97.5), best_pair_threshold_m=min(per), rate_mm_per_day=D / G * 1000, rate_m_per_yr=D / G * 365.25))
    O = pd.DataFrame(out); O.to_csv(f"{ol.OUT}/optical_detection_limit.csv", index=False, float_format="%.2f"); print(O.round(2).to_string())
    # the slope's own history over short gaps
    h = d[(d.kind != "long") & d.patch.isin(Z) & (d.gap >= 5) & (d.gap <= 60)].dropna(subset=["e"]); h["rate"] = h["len"] / h.gap
    print(h[h.a.str[5:7].isin(["07", "08", "09"])].pivot_table(index=["a", "b", "orbit", "gap"], columns="patch", values=["e", "n"]).round(1).to_string())
