#!/usr/bin/env python3
"""python make_figures.py CURVES_CSV SENSITIVITY_CSV OUT_DIR"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:                                     # optional house style; plain matplotlib works too
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
    apply_figure_style(sizes=(9, 8, 7))
except (KeyError, OSError, NameError):
    check_figure = lambda *a, **k: None
CUR, SEN, OUT = sys.argv[1:4]
c = pd.read_csv(CUR)
s = pd.read_csv(SEN)

# ---------------------------------------------------------------- (a)
SER = [("Ground sensor on every slope", "Ground on every slope, daily", None, "#222222", "-", "o"),
       ("Two-tier, watch opened freely (0.7 installations per slope-yr)",
        "Two-tier: S1 6 d + NISAR 12 d (delay 5 d), ground after 14 d", 1.1, "#B3400A", "-", "s"),
       ("Two-tier, strict watch (0.05 installations per slope-yr)",
        "Two-tier: S1 6 d + NISAR 12 d (delay 5 d), ground after 14 d", 3.0, "#E08A4F", "--", "D"),
       ("Hypothetical L-band every day (delay 5 d)", "NISAR 1 d, delay 5 d", None, "#6A51A3", "-.", "^"),
       ("Sentinel-1 6 d + NISAR 12 d (delay 5 d)", "S1 6 d + NISAR 12 d, NISAR delay 5 d", None, "#08519C", "-", "v"),
       ("Sentinel-1 6 d", "S1 6 d, delay 2 d", None, "#4292C6", "--", "P"),
       ("Sentinel-1 12 d", "S1 12 d, delay 2 d", None, "#4292C6", ":", "X")]
b = c[c.scenario == "base"]
fig, ax = plt.subplots(1, 2, figsize=(7.0, 4.5), sharey=True)
for a, L in zip(ax, (1, 7)):
    for lab, cf, kw, col, ls, mk in SER:
        d = b[(b.config == cf) & (b.Kw.isna() if kw is None else np.isclose(b.Kw, kw))]
        d = d[(d.far_per_slope_yr > 0.0012) & (d.index >= d.far_per_slope_yr.idxmax())]
        a.plot(d.far_per_slope_yr, d["p_warn_%dd" % L], color=col, ls=ls, marker=mk, ms=3.2, lw=1.3, label=lab)
    x = np.geomspace(0.001, 1, 60)
    a.plot(x, 1 - np.exp(-x * (90 - L) / 365), color="#8A8A8A", lw=3, alpha=.6, label="Alarms at random times (chance)", zorder=0)
    a.set_xscale("log")
    a.set_xlim(0.001, 1.7)
    a.set_ylim(-0.02, 1)
    a.set_xticks([0.001, 0.01, 0.1, 1], ["0.001", "0.01", "0.1", "1"])
    a.set_xlabel("False alarms per creeping slope and year")
    a.set_title("Warned at least %d day%s before failure" % (L, "" if L == 1 else "s"))
    a.grid(axis="y", color="#E3E3E3", lw=.6)
ax[0].set_ylabel("Simulated probability of a warning")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncols=2, frameon=False, fontsize=7)
fig.subplots_adjust(bottom=0.33, wspace=0.07, left=0.08, right=0.985, top=0.93)
# Shows: Warning probability against false alarms: line plot, two panels (at least 1 and 7 days ahead), seven sensor sets and chance.
# Methods: forecastsim_fig_a_curves.png
# 1. Simulated failing and creeping slopes, base scenario, odd-numbered slopes only.
# 2. Each marker is one alarm threshold; false alarms are alarm onsets on creeping slopes, warnings are onsets within 90 days before failure.
# 3. The grey band is the probability that an alarm raised at a random time falls in the same window.
fig.savefig(os.path.join(OUT, "forecastsim_fig_a_curves.png"))
print(check_figure(fig, os.path.join(OUT, "forecastsim_fig_a_curves.png"), final_width_in=7.2, min_pt=7))
plt.close(fig)

# ---------------------------------------------------------------- (b)
NAME = {"base": "Base", "episodes_monitored_sites": "Arrested accelerations as at monitored sites",
        "stress_creep": "Monsoon pulses, steps, fast ice (invented rates)", "T_short": "Run-up 30 d instead of 100 d",
        "T_long": "Run-up 300 d", "v0_slow": "Background creep 0.05 instead of 0.27 mm/d", "v0_fast": "Background creep 1.5 mm/d",
        "alpha_low": "Voight exponent 1.7 instead of 2.0", "alpha_high": "Voight exponent 2.3",
        "alias_wrong_cycle": "Lost phase read as slow motion", "alias_lower_bound": "Lost phase known to mean 'fast'",
        "smooth_gradient": "Smooth motion, 4x larger phase limit", "no_snow": "No snow gaps", "sat_noise_x2": "Satellite noise doubled",
        "sat_noise_half": "Satellite noise halved", "long_spans": "Pairs bridge gaps, spans up to 48 d",
        "episodes_mild": "Few, mild arrested accelerations", "fail_no_episodes": "No earlier episodes on failing slopes"}
d = s[s.far_target_per_slope_yr == 0.1]
sat, two = d[d.design == "satellite only"].set_index("scenario"), d[d.design == "two-tier"].set_index("scenario")
order = ["base"] + list((two.drop("base").retuned_p_warn_7d - two.retuned_p_warn_7d["base"]).sort_values().index)
y = np.arange(len(order))[::-1]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 4.9), sharey=True, gridspec_kw={"width_ratios": [1.25, 1]})
for t, col, mk, lab, dy in ((sat, "#08519C", "v", "Satellite only", .13), (two, "#B3400A", "s", "Two-tier (ground after 14 d)", -.13)):
    t = t.loc[order]
    p = t.retuned_p_warn_7d
    ax[0].errorbar(p, y + dy, xerr=np.clip([p - t.retuned_p_warn_7d_lo, t.retuned_p_warn_7d_hi - p], 0, None), fmt=mk, ms=4, color=col, lw=1, label=lab)
    ax[0].axvline(p["base"], color=col, lw=.7, ls=":", zorder=0)
    ax[1].plot(t.base_threshold_far, y + dy, mk, ms=4, color=col)
ax[1].axvline(0.1, color="#555555", lw=.9, ls="--", zorder=0)
ax[1].text(0.105, len(order) - .35, "target", fontsize=7, color="#555555", va="bottom")
ax[1].set_xscale("log")
ax[1].set_xlim(0.01, 0.7)
ax[1].set_xticks([0.01, 0.02, 0.05, 0.1, 0.2, 0.5], ["0.01", "0.02", "0.05", "0.1", "0.2", "0.5"])
ax[1].minorticks_off()
ax[0].set_xlim(0, 0.52)
ax[0].set_yticks(y, [NAME[k] for k in order])
ax[0].set_ylim(-.6, len(order) + .3)
ax[0].set_xlabel("P(warned at least 7 d ahead),\nthresholds tuned for each row")
ax[1].set_xlabel("False alarms per slope and year,\nbase thresholds kept")
for a in ax:
    a.grid(axis="both", color="#EBEBEB", lw=.6)
    a.set_axisbelow(True)
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncols=2, frameon=False, fontsize=8)
fig.subplots_adjust(left=0.345, right=0.985, bottom=0.2, top=0.98, wspace=0.06)
# Shows: Sensitivity to each assumption: dot plot, 18 scenarios by row, satellite only and two-tier; left warning probability, right false alarms.
# Methods: forecastsim_fig_b_sensitivity.png
# 1. One simulated population per scenario; one assumption changed at a time.
# 2. Left: thresholds chosen again on even-numbered slopes, result on odd-numbered slopes; bars are 95 % intervals from resampling whole slopes.
# 3. Right: thresholds tuned on the base scenario are kept and the false alarms they would really give are counted.
fig.savefig(os.path.join(OUT, "forecastsim_fig_b_sensitivity.png"))
print(check_figure(fig, os.path.join(OUT, "forecastsim_fig_b_sensitivity.png"), final_width_in=7.2, min_pt=7))
plt.close(fig)
