"""whichslope: forward-in-time scoring of history, simple and regional lists. Rule: data/whichslope/FROZEN_RULE.md."""
import sys
import json
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

P = "./data/cloud/pastplaces/pastplaces_all/frozen/"
OUT = "./data/whichslope/"
SEED = 20261224
END = {"STE": 2019, "GLBA": 2020, "CHU": 2024}
FB = ["slope", "elev_z"]
FR = ["slope", "slope250", "relief1k", "tpi1k", "curv", "north", "east", "elev_z", "rk_meta", "rk_plut", "rk_volc", "dist_ice", "icefrac"]
NB = 2000

cases = pd.read_csv(P + "cases.csv")
cases = cases[cases.region.isin(END)].copy()
bg = pd.read_parquet(P + "background_ground.parquet")
bg = bg[(bg["set"] == "main") & bg.region.isin(END)].copy()


def pois_ci(k, expo):
    lo = chi2.ppf(0.025, 2 * k) / 2 if k > 0 else 0.0
    hi = chi2.ppf(0.975, 2 * k + 2) / 2
    return lo / expo, hi / expo


def wrank(score, w):
    """Share of area with a score at or above each cell's score (0 = best)."""
    o = np.argsort(-score, kind="stable")
    cw = np.cumsum(w[o]) / w.sum()
    r = np.empty(len(score))
    r[o] = cw
    return r


def rank_of(val, score, w):
    """Area share of ground scoring strictly higher than val (position a point would take)."""
    o = np.argsort(score)
    s = score[o]
    cw = np.concatenate([[0], np.cumsum(w[o])])
    idx = np.searchsorted(s, val, side="right")
    return (cw[-1] - cw[idx]) / cw[-1]


def dedupe(late):
    late = late.sort_values(["year", "id"]).reset_index(drop=True)
    keep = np.ones(len(late), bool)
    xy = late[["x", "y"]].values
    for i in range(len(late)):
        if not keep[i]:
            continue
        d = np.hypot(*(xy - xy[i]).T)
        dup = (d < 500) & (np.arange(len(late)) > i)
        keep[dup] = False
    return late[keep].copy()


def fit(early, g, feats, rng):
    idx = rng.choice(len(g), size=min(5000, len(g)), replace=False)
    X = np.vstack([early[feats].values, g[feats].values[idx]])
    y = np.r_[np.ones(len(early)), np.zeros(len(idx))]
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1, class_weight="balanced", max_iter=2000))
    m.fit(X, y)
    return m


def run(split_year, tag, drop_same_scar=False):
    rows, ev = [], []
    for reg in END:
        g = bg[bg.region == reg].reset_index(drop=True)
        w = g.cell_km2.values.astype(float)
        area = w.sum()
        c = cases[cases.region == reg]
        early = c[c.year <= split_year]
        late = dedupe(c[c.year > split_year])
        n_late_raw = int((c.year > split_year).sum())
        tree = cKDTree(early[["x", "y"]].values)
        dg = tree.query(g[["x", "y"]].values)[0]
        dl = tree.query(late[["x", "y"]].values)[0]
        if drop_same_scar:
            late = late[dl >= 500].copy()
            dl = tree.query(late[["x", "y"]].values)[0]
        indom = (late.slope.values >= 30)
        rng = np.random.default_rng(SEED)
        mB = fit(early, g, FB, rng)
        rng = np.random.default_rng(SEED)
        mR = fit(early, g, FR, rng)
        sB_g, sR_g = mB.decision_function(g[FB].values), mR.decision_function(g[FR].values)
        sB_l, sR_l = mB.decision_function(late[FB].values), mR.decision_function(late[FR].values)
        # area ranks (0 best); events outside the domain get rank 1 (missed by every list)
        rH_g = wrank(-dg, w)
        rR_g = wrank(sR_g, w)
        rH = np.array([rank_of(-d, -dg, w) for d in dl])
        rB = np.array([rank_of(s, sB_g, w) for s in sB_l])
        rR = np.array([rank_of(s, sR_g, w) for s in sR_l])
        sHR_g = -(rH_g + rR_g) / 2
        rHR = np.array([rank_of(-(a + b) / 2, sHR_g, w) for a, b in zip(rH, rR)])
        for r in (rH, rB, rR, rHR):
            r[~indom] = 1.0
        aH2 = w[dg <= 2000].sum() / area
        inH2 = (dl <= 2000) & indom
        years = END[reg] - split_year
        e = pd.DataFrame({"region": reg, "id": late.id.values, "year": late.year.values, "block": late.block.values, "indom": indom,
                          "d_hist_m": dl, "inH2": inH2, "rH": rH, "rB": rB, "rR": rR, "rHR": rHR, "aH2": aH2,
                          "area_km2": area, "years": years})
        ev.append(e)
        rows.append({"split": tag, "region": reg, "list_events": len(early), "later_events_raw": n_late_raw, "later_events": len(late),
                     "later_in_domain": int(indom.sum()), "searched_km2": area, "H2_km2": aH2 * area, "H2_share_area": aH2, "years": years})
    return pd.DataFrame(rows), pd.concat(ev, ignore_index=True)


def summarise(ev, tag, rng):
    out = []

    def stats(e):
        d = {}
        d["H2"] = e.inH2.mean()
        d["B_at_H2"] = (e.rB <= e.aH2).mean()
        d["R_at_H2"] = (e.rR <= e.aH2).mean()
        d["H2_minus_B"] = d["H2"] - d["B_at_H2"]
        d["H2_minus_R"] = d["H2"] - d["R_at_H2"]
        for q in (0.01, 0.05, 0.10, 0.20):
            for k in ("H", "B", "R", "HR"):
                d[f"{k}_top{int(q*100)}"] = (e["r" + k] <= q).mean()
        d["HR_minus_H_top5"] = d["HR_top5"] - d["H_top5"]
        d["HR_minus_R_top5"] = d["HR_top5"] - d["R_top5"]
        return d

    for name, e in [(r, ev[ev.region == r]) for r in END] + [("pooled", ev)]:
        if len(e) == 0:
            continue
        base = stats(e)
        blocks = e.block.unique()
        groups = {b: e[e.block == b] for b in blocks}
        boot = []
        for _ in range(NB):
            pick = rng.choice(blocks, size=len(blocks), replace=True)
            boot.append(stats(pd.concat([groups[b] for b in pick])))
        boot = pd.DataFrame(boot)
        for k, v in base.items():
            out.append({"split": tag, "region": name, "n": len(e), "measure": k, "value": v,
                        "lo": boot[k].quantile(0.025), "hi": boot[k].quantile(0.975)})
        # rates
        if name == "pooled":
            reg = ev.groupby("region").first()
            a_in = (reg.aH2 * reg.area_km2 * reg.years).sum()
            a_out = ((1 - reg.aH2) * reg.area_km2 * reg.years).sum()
        else:
            a_in = e.aH2.iloc[0] * e.area_km2.iloc[0] * e.years.iloc[0]
            a_out = (1 - e.aH2.iloc[0]) * e.area_km2.iloc[0] * e.years.iloc[0]
        k_in = int(e.inH2.sum())
        k_out = int((e.indom & ~e.inH2).sum())
        for lab, k, a in (("rate_in_H2_per1000km2yr", k_in, a_in), ("rate_out_H2_per1000km2yr", k_out, a_out)):
            lo, hi = pois_ci(k, a)
            out.append({"split": tag, "region": name, "n": k, "measure": lab, "value": 1000 * k / a, "lo": 1000 * lo, "hi": 1000 * hi})
        rr = (boot["H2"] * 0)  # placeholder to keep shapes; rate ratio by block bootstrap below
        ratios = []
        for _ in range(NB):
            pick = rng.choice(blocks, size=len(blocks), replace=True)
            b = pd.concat([groups[x] for x in pick])
            ki, ko = b.inH2.sum(), (b.indom & ~b.inH2).sum()
            ratios.append((ki / a_in) / (ko / a_out) if ko > 0 else np.nan)
        ratios = np.array(ratios)
        out.append({"split": tag, "region": name, "n": len(e), "measure": "rate_ratio_in_over_out",
                    "value": (k_in / a_in) / (k_out / a_out) if k_out else np.nan,
                    "lo": np.nanquantile(ratios, 0.025), "hi": np.nanquantile(ratios, 0.975)})
    return pd.DataFrame(out)


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    allsum, allcount, allev = [], [], []
    for split_year, tag, drop in ((2004, "main", False), (2014, "strict", False), (2004, "main_no_same_scar", True), (2014, "strict_no_same_scar", True)):
        cnt, ev = run(split_year, tag, drop)
        ev["split"] = tag
        allcount.append(cnt)
        allev.append(ev)
        allsum.append(summarise(ev, tag, rng))
    pd.concat(allcount).to_csv(OUT + "counts.csv", index=False)
    pd.concat(allev).to_csv(OUT + "later_events_scored.csv", index=False)
    s = pd.concat(allsum)
    s.to_csv(OUT + "results.csv", index=False)
    pd.set_option("display.width", 250, "display.max_rows", 500)
    print(pd.concat(allcount).round(3).to_string(index=False))
    key = ["H2", "B_at_H2", "R_at_H2", "H2_minus_B", "H2_minus_R", "H_top5", "B_top5", "R_top5", "HR_top5", "HR_minus_H_top5", "HR_minus_R_top5",
           "H_top1", "H_top10", "B_top10", "R_top10", "HR_top10", "H_top20", "B_top20", "R_top20",
           "rate_in_H2_per1000km2yr", "rate_out_H2_per1000km2yr", "rate_ratio_in_over_out"]
    for tag in s.split.unique():
        t = s[(s.split == tag) & s.measure.isin(key)].copy()
        t["txt"] = t.apply(lambda r: f"{r.value:.2f} ({r.lo:.2f},{r.hi:.2f})", axis=1)
        print("\n==", tag)
        print(t.pivot(index="measure", columns="region", values="txt").reindex(key).to_string())
