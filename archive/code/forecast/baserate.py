"""Closed-form arithmetic for the forecast track (no simulation, no random numbers).
 A. Sensor dynamic range: noise floor vs phase-aliasing limit per interferogram, C-band vs L-band.
 B. Idealised limit of a ratio alarm: a perfect continuous sensor, failing slopes v = v0 (1 + (T/tau)^p), creeping
    slopes with episodes that reach (1 + R) v0. Lead time = T / (K-1)^(1/p); false alarms/yr = rate * P(R >= K-1).
    Numerical quadrature over the prior in cluster/prior.json.
 C. Base rate: N moving slopes, annual failure probability q, sensitivity, specificity; one tier and two tiers.
Run: python code/runlocal.py code/forecast/baserate.py
"""
import json
import math
import numpy as np

HERE = "./code/forecast/"
cfg = json.load(open(HERE + "cluster/prior.json"))
out = []
P = lambda s="": (print(s), out.append(s))

Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))

P("A. Dynamic range of one interferogram (line of sight). floor = 2 sigma / span, aliasing = lambda/4 per revisit")
P("%-8s %8s %10s %14s %16s %18s" % ("sensor", "revisit", "sigma_mm", "floor mm/day", "alias mm/day", "offset-track mm/day"))
for name in ("S1", "NISAR"):
    s = cfg["sensors"][name]
    for dt in (12, 6, 3, 1):
        P("%-8s %6d d %10.1f %14.2f %16.2f %18.1f   (floor with 48 d stacking %.3f)" % (
            name, dt, s["sigma_mm"], 2 * s["sigma_mm"] / dt, s["wavelength_mm"] / 4 / dt, s["ot_min_mm"] / dt,
            2 * s["sigma_mm"] / 48))
P("Reported for Langtang Lirung (ICIMOD via Mongabay, not measured by us): Sentinel-1 40 cm LOS in 48 d = %.1f mm/day;"
  " NISAR 30 cm in 24 d = %.1f mm/day." % (400 / 48, 300 / 24))
P("  -> per 12 d pair: %.0f mm and %.0f mm, against aliasing limits of %.1f mm (C) and %.1f mm (L)." % (
    400 / 48 * 12, 300 / 24 * 12, 55.5 / 4, 238 / 4))


def ideal(pr, K, L):
    """P(lead >= L) for threshold K, perfect sensor: T >= L (K-1)^(1/p), T lognormal, alpha truncated normal."""
    al = np.linspace(pr["alpha_min"], pr["alpha_max"], 400)
    w = np.exp(-0.5 * ((al - pr["alpha_mean"]) / pr["alpha_sd"]) ** 2)
    w /= w.sum()
    p = 1 / (al - 1)
    need = L * (K - 1) ** (1 / p)
    z = (np.log(need) - np.log(pr["T_median_d"])) / pr["T_sigma_ln"]
    return float(sum(wi * (1 - Phi(zi)) for wi, zi in zip(w, z)))


def far(pr, K):
    z = (math.log(K - 1) - math.log(pr["episode_R_median"])) / pr["episode_R_sigma_ln"]
    return pr["episode_rate_per_yr"] * (1 - Phi(z))


def K_for_far(pr, target):
    lo, hi = 1.0001, 1e6
    if far(pr, lo) <= target:
        return lo
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if far(pr, mid) > target:
            lo = mid
        else:
            hi = mid
    return hi


P()
P("B. Idealised limit (perfect continuous sensor, no noise, no latency). Upper bound for any real sensor.")
P("%-26s %10s %8s | P(warn >= 1, 3, 7, 14 d)" % ("prior scenario", "FAR /yr", "K"))
ideal_rows = []
for sc, ov in cfg["scenarios"].items():
    if sc in ("smooth_gradient", "phase_only", "no_snow", "v0_slow", "v0_fast"):
        continue
    pr = dict(cfg["base"]); pr.update(ov)
    for tg in (1.0, 0.1, 0.01):
        if tg >= pr["episode_rate_per_yr"]:
            K = 1.0001
        else:
            K = K_for_far(pr, tg)
        ps = [ideal(pr, K, L) for L in (1, 3, 7, 14)]
        ideal_rows.append((sc, tg, K, ps))
        P("%-26s %10.2f %8.1f | %s" % (sc, tg, K, "  ".join("%.2f" % x for x in ps)))

P()
P("C. Base rate. q = annual probability that a monitored moving slope fails catastrophically.")
P("   sens = P(alert | fails), fa = P(at least one false alert in a year | does not fail) = 1 - specificity.")
P("%8s %8s %6s %7s | %10s %12s %10s %14s" % ("N", "q", "sens", "fa", "true/yr", "false/yr", "PPV", "false per true"))
base_rows = []
for N in (1000, 10000, 100000):
    for q in (1e-2, 1e-3, 1e-4):
        for sens, fa in ((0.8, 0.1), (0.8, 0.01), (0.5, 0.001)):
            tp = N * q * sens
            fp = N * (1 - q) * fa
            base_rows.append((N, q, sens, fa, tp, fp))
            if N == 10000:
                P("%8d %8.0e %6.2f %7.3f | %10.2f %12.1f %10.4f %14.1f" % (N, q, sens, fa, tp, fp, tp / (tp + fp), fp / tp))
P("   (false per true does not depend on N; only the absolute counts scale with N)")
P()
P("   Two tiers. watch: sens1, fa1 (cheap, satellite). run: sens2, fa2 evaluated only on watched slopes.")
P("   independent errors: sens = sens1*sens2, fa = fa1*fa2. correlated: the creeping slopes that trip 'watch' are the")
P("   ones that look most like failures, so fa2 among them is c times larger (c = 5 shown).")
P("%8s | %5s %5s %5s %6s | %10s %10s %12s %12s %14s %14s" % ("q", "s1", "fa1", "s2", "fa2", "watch/yr", "true/yr", "false ind", "false c=5", "F/T ind", "F/T c=5"))
N = 10000
for q in (1e-2, 1e-3, 1e-4):
    for s1, f1, s2, f2 in ((0.9, 0.2, 0.9, 0.05), (0.9, 0.2, 0.9, 0.01), (0.95, 0.5, 0.85, 0.01), (0.8, 0.05, 0.9, 0.01)):
        tp = N * q * s1 * s2
        fi = N * (1 - q) * f1 * f2
        fc = N * (1 - q) * f1 * min(1, 5 * f2)
        watch = N * q * s1 + N * (1 - q) * f1
        P("%8.0e | %5.2f %5.2f %5.2f %6.3f | %10.0f %10.2f %12.1f %12.1f %14.1f %14.1f" % (q, s1, f1, s2, f2, watch, tp, fi, fc, fi / tp, fc / tp))
P()
P("   Break-even: one false alarm per true one needs fa = sens*q/(1-q): q=1e-3, sens=0.8 -> fa = %.1e per slope-year" % (0.8e-3 / 0.999))
P("   = one false 'run' per %.0f slope-years." % (1 / (0.8e-3 / 0.999)))
open("./data/forecast/baserate.txt", "w").write("\n".join(out))
