#!/usr/bin/env python3
"""Secondary tables from the merged run:  python analyse.py RUN_DIR SETTINGS V1_DIR OUT_DIR

  forecastsim_sensitivity.csv   headline result per scenario, re-tuned and with the base thresholds kept
  forecastsim_gains.csv         paired differences: shorter revisit, shorter delay, two-tier minus satellite only
  forecastsim_equal_rate.csv    base scenario interpolated to exactly equal false-alarm rates (added after the run)
  forecastsim_deploy_cap.csv    two-tier with a cap on ground deployments (added AFTER seeing that the main rule always
                                chose the lowest watch threshold)
  forecastsim_v1_vs_v2.csv      original sim.py against sim2.py, base scenario
"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim2 as m  # noqa: E402

RUN, SETTINGS, V1, OUT = sys.argv[1:5]
cfg = json.load(open(SETTINGS))
LEADS = cfg["leads_d"]
NC, NW, NK = len(cfg["configs"]), len(cfg["Kw_grid"]), len(cfg["K_grid"])
SAT = "S1 6 d + NISAR 12 d, NISAR delay 5 d"
TWO = "Two-tier: S1 6 d + NISAR 12 d (delay 5 d), ground after 14 d"
CUR = list(csv.DictReader(open(os.path.join(RUN, "forecastsim_curves.csv"), newline="")))
SUM = list(csv.DictReader(open(os.path.join(RUN, "forecastsim_summary.csv"), newline="")))
summ = {(r["scenario"], r["config"], float(r["far_target_per_slope_yr"])): r for r in SUM}
curv = {(r["scenario"], r["config"], r["Kw"], r["K"]): r for r in CUR}
scen = list(dict.fromkeys(r["scenario"] for r in SUM))

# 1. sensitivity ---------------------------------------------------------------------------------------------------
rows = []
for sc in scen:
    for name, short in ((SAT, "satellite only"), (TWO, "two-tier")):
        for tg in (0.1, 0.01):
            r, b = summ[sc, name, tg], summ["base", name, tg]
            k = curv.get((sc, name, b["Kw"], b["K"]))
            o = {"scenario": sc, "design": short, "far_target_per_slope_yr": tg}
            for L in (1, 7):
                for e in ("", "_lo", "_hi"):
                    o["retuned_p_warn_%dd%s" % (L, e)] = float(r["p_warn_%dd%s" % (L, e)])
                o["chance_%dd" % L] = float(r["chance_creeper_%dd" % L])
            o["retuned_far"] = float(r["far_per_slope_yr"])
            o["base_threshold_p_warn_1d"] = float(k["p_warn_1d"])
            o["base_threshold_p_warn_7d"] = float(k["p_warn_7d"])
            o["base_threshold_far"] = float(k["far_per_slope_yr"])
            rows.append(o)
m.write_csv(os.path.join(OUT, "forecastsim_sensitivity.csv"), rows)


# 2 and 3 need the slope-level arrays of the base scenario ----------------------------------------------------------
F, C = m.load(os.path.join(RUN, "base"), "fail"), m.load(os.path.join(RUN, "base"), "creep")
YRS = (cfg["base"]["t_end_d"] - cfg["base"]["warmup_d"]) / m.YEAR
n = min(len(F["n"]), len(C["n"]))
A, B = np.arange(0, n, 2), np.arange(1, n, 2)
rng = np.random.default_rng(7)
R = cfg["bootstrap_reps"]
W = [np.stack([np.bincount(rng.integers(0, len(A), len(A)), minlength=len(A)) for _ in range(R)]).astype(np.float32)
     / len(A) for _ in range(4)]                            # train fail, train creep, test fail, test creep
names = [c["name"] for c in cfg["configs"]] + [c["name"] for c in cfg["cue_configs"]]


def cols(name):
    i = names.index(name)
    return [i] if i < NC else [NC + (i - NC) * NW + w for w in range(NW)]


def boot(name, target, cap=None):
    """Point estimates and bootstrap draws for one design; thresholds chosen on the training half each time."""
    c = cols(name)
    far = C["n"][:, c].reshape(len(C["n"]), -1).astype(np.float32) / YRS
    lead = F["lead"][:, c, 0].reshape(len(F["n"]), -1).astype(np.float32)
    P = [(lead >= L).astype(np.float32) for L in LEADS]
    pt = np.mean(P, axis=0)
    fa, pa = far[A].mean(0), pt[A].mean(0)
    fab, pab = W[1] @ far[A], W[0] @ pt[A]
    dep = None
    if len(c) > 1:
        dep = np.repeat(C["wn"][:, names.index(name) - NC].astype(np.float32), NK, axis=1) / YRS
        if cap is not None:
            da, dab = dep[A].mean(0), W[1] @ dep[A]
            fa, fab = np.where(da <= cap, fa, 9e9), np.where(dab <= cap, fab, 9e9)
    i, ok = m.pick(fa, pa, target)
    ib, okb = m.pick(fab, pab, target)
    r = np.arange(R)
    out = {"p%d" % L: (p[B].mean(0)[i] * ok, (W[2] @ p[B])[r, ib] * okb) for L, p in zip(LEADS, P)}
    out["far"] = (far[B].mean(0)[i] * ok, (W[3] @ far[B])[r, ib] * okb)
    if dep is not None:
        out["dep"] = (dep[B].mean(0)[i] * ok, (W[3] @ dep[B])[r, ib] * okb)
        out["Kw"], out["K"] = cfg["Kw_grid"][i // NK], cfg["K_grid"][i % NK]
    return out


def boot_equal(name, target):
    """Performance at EXACTLY the target rate: linear interpolation in log false-alarm rate along the threshold curve of the
    test half (two-tier: watch threshold fixed at the lowest value). Added after the run: the threshold grid is coarse, so
    designs chosen by 'rate <= target' sit at different true rates."""
    c = cols(name)[:1]
    far = C["n"][:, c[0]].astype(np.float32) / YRS
    lead = F["lead"][:, c[0], 0].astype(np.float32)
    f0, fb = far[B].mean(0), W[3] @ far[B]
    out = {}
    for L in LEADS:
        p = (lead[B] >= L).astype(np.float32)
        p0, pb = p.mean(0), W[2] @ p

        def at(f, q):
            k = int(np.argmax(f))                               # below its peak the rate falls steadily with K
            f, q = f[k:], q[k:]
            ok = f > 0
            if f[0] < target:
                return q[0]                                     # target never reached: value at the lowest threshold
            return np.interp(np.log(target), np.log(f[ok][::-1]), q[ok][::-1])
        out["p%d" % L] = (at(f0, p0), np.array([at(x, y) for x, y in zip(fb, pb)]))
    out["reached"] = bool(f0.max() >= target)
    return out


def ci(x):
    return np.percentile(x, [2.5, 97.5])


pairs = [("revisit 12 -> 6 d (NISAR, delay 5 d)", "NISAR 6 d, delay 5 d", "NISAR 12 d, delay 5 d"),
         ("revisit 12 -> 3 d (NISAR, delay 5 d)", "NISAR 3 d, delay 5 d", "NISAR 12 d, delay 5 d"),
         ("revisit 12 -> 1 d (NISAR, delay 5 d)", "NISAR 1 d, delay 5 d", "NISAR 12 d, delay 5 d"),
         ("delay 18 -> 5 d (NISAR, 12 d revisit)", "NISAR 12 d, delay 5 d", "NISAR 12 d, delay 18 d"),
         ("delay 18 -> 2 d (NISAR, 12 d revisit)", "NISAR 12 d, delay 2 d", "NISAR 12 d, delay 18 d"),
         ("delay 18 -> 5 d (NISAR, 3 d revisit)", "NISAR 3 d, delay 5 d", "NISAR 3 d, delay 18 d"),
         ("delay 18 -> 5 d (NISAR, 1 d revisit)", "NISAR 1 d, delay 5 d", "NISAR 1 d, delay 18 d"),
         ("revisit 12 -> 6 d (Sentinel-1, delay 2 d)", "S1 6 d, delay 2 d", "S1 12 d, delay 2 d"),
         ("delay 2 -> 1 d (Sentinel-1, 6 d revisit)", "S1 6 d, delay 1 d", "S1 6 d, delay 2 d"),
         ("NISAR delay 18 -> 5 d in S1 6 d + NISAR 12 d", SAT, "S1 6 d + NISAR 12 d, NISAR delay 18 d"),
         ("ground sensors after satellite watch, against satellite only", TWO, SAT),
         ("ground deployment 30 -> 3 d", TWO.replace("14 d", "3 d"), TWO.replace("14 d", "30 d"))]
rows, cache = [], {}
for tg in cfg["far_targets_per_slope_yr"]:
    for label, a, b in pairs:
        for x in (a, b):
            if (x, tg) not in cache:
                cache[x, tg] = boot(x, tg)
                cache["eq", x, tg] = boot_equal(x, tg)
        o = {"change": label, "far_target_per_slope_yr": tg}
        for L in LEADS:
            pa, pb = cache[a, tg]["p%d" % L], cache[b, tg]["p%d" % L]
            o["gain_%dd" % L] = pa[0] - pb[0]
            o["gain_%dd_lo" % L], o["gain_%dd_hi" % L] = ci(pa[1] - pb[1])
            pa, pb = cache["eq", a, tg]["p%d" % L], cache["eq", b, tg]["p%d" % L]
            o["equalrate_gain_%dd" % L] = pa[0] - pb[0]
            o["equalrate_gain_%dd_lo" % L], o["equalrate_gain_%dd_hi" % L] = ci(pa[1] - pb[1])
        rows.append(o)
m.write_csv(os.path.join(OUT, "forecastsim_gains.csv"), rows)

rows = []
for x in names:
    for tg in cfg["far_targets_per_slope_yr"]:
        e = cache.get(("eq", x, tg)) or boot_equal(x, tg)
        o = {"config": x, "false_alarms_per_slope_yr": tg, "rate_reachable": int(e["reached"])}
        for L in LEADS:
            o["p_%dd" % L], (o["p_%dd_lo" % L], o["p_%dd_hi" % L]) = e["p%d" % L][0], ci(e["p%d" % L][1])
        rows.append(o)
m.write_csv(os.path.join(OUT, "forecastsim_equal_rate.csv"), rows)

rows = []
for tg in (0.1, 0.01):
    for cap in (None, 0.3, 0.1, 0.03):
        b = boot(TWO, tg, cap)
        o = {"far_target_per_slope_yr": tg, "deployment_cap_per_slope_yr": "none" if cap is None else cap, "Kw": b["Kw"],
             "K": b["K"]}
        for k in ("far", "dep") + tuple("p%d" % L for L in LEADS):
            o[k], (o[k + "_lo"], o[k + "_hi"]) = b[k][0], ci(b[k][1])
        rows.append(o)
m.write_csv(os.path.join(OUT, "forecastsim_deploy_cap.csv"), rows)

# 4. v1 against v2 ---------------------------------------------------------------------------------------------------
v1 = {(r["config"], float(r["far_target_per_slope_yr"])): r for r in
      csv.DictReader(open(os.path.join(V1, "summary.csv"), newline=""))}
match = [("C_12d (Sentinel-1, one satellite)", "S1 12 d, delay 2 d"),
         ("C_6d (Sentinel-1, two satellites)", "S1 6 d, delay 2 d"), ("L_12d (NISAR)", "NISAR 12 d, delay 2 d"),
         ("L_3d", "NISAR 3 d, delay 2 d"), ("L_1d", "NISAR 1 d, delay 2 d"),
         ("C_6d + L_12d (Sentinel-1 and NISAR)", "S1 6 d + NISAR 12 d, NISAR delay 2 d"),
         ("ground sensor on every slope (daily solution)", "Ground on every slope, daily"),
         ("cue: C_6d + L_12d -> ground hourly, 14 d to deploy",
          "Two-tier: S1 6 d + NISAR 12 d (delay 2 d), ground after 14 d"),
         ("cue: C_12d -> ground hourly, 14 d to deploy", "Two-tier: S1 12 d, ground after 14 d")]
rows = []
for a, b in match:
    for tg in cfg["far_targets_per_slope_yr"]:
        r, s = v1[a, tg], summ["base", b, tg]
        rows.append({"design": b, "v1_name": a, "far_target_per_slope_yr": tg,
                     **{"v1_p_%dd" % L: float(r["p_warn_%dd" % L]) for L in LEADS},
                     **{"v2_p_%dd" % L: float(s["p_warn_%dd" % L]) for L in LEADS},
                     **{"v2_chance_%dd" % L: float(s["chance_creeper_%dd" % L]) for L in LEADS}})
m.write_csv(os.path.join(OUT, "forecastsim_v1_vs_v2.csv"), rows)
print("analyse.py done:", n, "slopes per population, scenarios:", len(scen))
