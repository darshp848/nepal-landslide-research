#!/usr/bin/env python3
"""EXPLORATORY: python explore_fewslope.py SIM_DIR SETTINGS FITS SUMMARY OUT_DIR   (plan: explore_plan.md)"""
import copy, csv, json, os, sys
import numpy as np
SIM, SETTINGS, FITS, SUMMARY, OUT = sys.argv[1:6]
sys.path.insert(0, SIM)
import sim2 as m
cfg = json.load(open(SETTINGS))
SAT, TWO = "S1 6 d + NISAR 12 d, NISAR delay 5 d", "Two-tier: S1 6 d + NISAR 12 d (delay 5 d), ground after 14 d"
rng = np.random.default_rng(20261224)

fits = [r for r in csv.DictReader(open(FITS)) if r["failed"] == "1"]
slopes = list(dict.fromkeys(r["slope"] for r in fits))
fl = lambda r, k: float(r[k])
A, T = {}, {}
for s in slopes:
    rs = [r for r in fits if r["slope"] == s]
    A[s] = (np.median([fl(r, "alpha") for r in rs]), np.median([(fl(r, "alpha_hi") - fl(r, "alpha_lo")) / 2 for r in rs]))
    rt = [r for r in rs if float(r["Tstar_resolved"]) == 1]
    if rt:
        T[s] = (np.median([np.log(fl(r, "Tstar_d")) for r in rt]),
                min(1.5, np.median([np.log(fl(r, "Tstar_hi") / fl(r, "Tstar_lo")) / 2 for r in rt])))

def posterior(d, scale, n):
    """Normal-normal model with half-normal tau, by grid: n draws of (mu, tau)."""
    y, s = np.array(list(d.values())).T
    tau = np.linspace(0, 6 * scale, 3001)
    w = 1 / (s[None] ** 2 + tau[:, None] ** 2)
    V = 1 / w.sum(1)
    mu = V * (w * y).sum(1)
    lp = -0.5 * (tau / scale) ** 2 + 0.5 * np.log(w).sum(1) + 0.5 * np.log(V) - 0.5 * (w * (y - mu[:, None]) ** 2).sum(1)
    p = np.exp(lp - lp.max()); p /= p.sum()
    i = rng.choice(len(tau), n, p=p)
    return mu[i] + np.sqrt(V[i]) * rng.standard_normal(n), tau[i]

rep = {"alpha_per_slope": A, "lnT_per_slope": T}
for nm, d, sc in (("alpha", A, 0.25), ("lnT", T, 1.0)):
    for f in (1, 2):
        mu, tau = posterior(d, sc * f, 200000)
        new = mu + tau * rng.standard_normal(len(mu))
        rep["%s_scale_x%d" % (nm, f)] = {"mu": np.percentile(mu, [2.5, 50, 97.5]).tolist(), "tau": np.percentile(tau, [2.5, 50, 97.5]).tolist(),
                                        "new_slope": np.percentile(new, [2.5, 50, 97.5]).tolist()}
    loo = {}
    for s in d:
        mu, tau = posterior({k: v for k, v in d.items() if k != s}, sc, 100000)
        new = mu + tau * rng.standard_normal(len(mu)) + d[s][1] * rng.standard_normal(len(mu))
        lo, hi = np.percentile(new, [2.5, 97.5])
        loo[s] = [float(lo), float(hi), float(d[s][0]), bool(lo <= d[s][0] <= hi)]
    rep[nm + "_leave_one_out"] = loo
json.dump(rep, open(os.path.join(OUT, "explore_posterior.json"), "w"), indent=1, default=float)

summ = {(r["config"], float(r["far_target_per_slope_yr"])): r for r in csv.DictReader(open(SUMMARY, newline="")) if r["scenario"] == "base"}
c = copy.deepcopy(cfg)
c["configs"] = [x for x in cfg["configs"] if x["name"] == SAT]
c["cue_configs"] = [x for x in cfg["cue_configs"] if x["name"] == TWO]
nd, n = 40, 6000
nk, Ks, Kw = len(cfg["K_grid"]), cfg["K_grid"], cfg["Kw_grid"]
yrs = (cfg["base"]["t_end_d"] - cfg["base"]["warmup_d"]) / m.YEAR
even, odd = np.arange(0, n, 2), np.arange(1, n, 2)
rows = []
for f in (1, 2):
    ma, ta = posterior(A, 0.25 * f, nd)
    mt, tt = posterior(T, 1.0 * f, nd)
    for d in range(nd):
        sc = "explore_fewslope_x%d_%02d" % (f, d)
        c["scenarios"] = {sc: {"alpha_mean": ma[d], "alpha_sd": max(ta[d], 0.01), "T_median_d": float(np.exp(mt[d])), "T_sigma_ln": max(tt[d], 0.05)}}
        Fa, Cr = m.simulate(c, sc, "fail", np.arange(n)), m.simulate(c, sc, "creep", np.arange(n))
        for name, cl in ((SAT, [0]), (TWO, list(range(1, 1 + len(Kw))))):
            far = Cr["n"][:, cl].reshape(n, -1) / yrs
            L = Fa["lead"][:, cl, 0].reshape(n, -1)
            b = summ[name, 0.1]
            j0 = (Kw.index(float(b["Kw"])) if b["Kw"] else 0) * nk + int(np.argmin(np.abs(np.array(Ks) - float(b["K"]))))
            pt = np.mean([(L[even] >= x).mean(0) for x in cfg["leads_d"]], 0)
            i, ok = m.pick(far[even].mean(0), pt, 0.1)
            rows.append({"prior_scale": f, "draw": d, "design": name, "alpha_mean": ma[d], "alpha_sd": ta[d], "T_median_d": float(np.exp(mt[d])),
                         "T_sigma_ln": tt[d], "retuned_far": far[odd, i].mean(), "retuned_p1": (L[odd, i] >= 1).mean() * ok,
                         "retuned_p7": (L[odd, i] >= 7).mean() * ok, "base_threshold_far": far[:, j0].mean(),
                         "base_threshold_p1": (L[:, j0] >= 1).mean(), "base_threshold_p7": (L[:, j0] >= 7).mean()})
        print(sc, flush=True)
m.write_csv(os.path.join(OUT, "explore_fewslope.csv"), rows)
print("EXPLORE DONE", flush=True)
