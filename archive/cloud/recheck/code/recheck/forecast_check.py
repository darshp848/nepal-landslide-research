"""recheck, item 5: sim2.py unchanged, new seed, fewer sensor sets; my own scoring. Question: does the satellite watch earn the 39 %, or the ground sensors it scatters?
usage: python forecast_check.py OUTDIR N"""
import sys, os, json, numpy as np, pandas as pd
PKT = os.environ.get("PKT", "./work/pkt"); sys.path.insert(0, PKT + "/forecastsim"); import sim2 as M
OUT, n = sys.argv[1], int(sys.argv[2]); cfg = json.load(open(PKT + "/forecastsim/settings_sim2.json")); cfg["seed"] = 20261225
cfg["configs"] = [c for c in cfg["configs"] if c["name"] in ("S1 6 d + NISAR 12 d, NISAR delay 5 d", "Ground on every slope, daily")]; cfg["cue_configs"] = [c for c in cfg["cue_configs"] if c["name"].endswith("(delay 5 d), ground after 14 d")]
cfg["scenarios"]["monitored episodes + short run-up"] = dict(cfg["scenarios"]["episodes_monitored_sites"], T_median_d=30.0)
K, Kw = np.array(cfg["K_grid"]), cfg["Kw_grid"]; ev = np.arange(n) % 2 == 0; L = (1, 3, 7, 14); R = []
def score(F, C, t, target):
    """threshold from even slopes, result from odd ones"""
    yr = (cfg["base"]["t_end_d"] - cfg["base"]["warmup_d"]) / 365.; far = lambda m: C["n"][m][:, t].mean(0) / yr; w = lambda m: np.array([(F["lead"][m][:, t, 0] >= l).mean(0) for l in L])
    a = far(ev); ok = np.flatnonzero(a <= target); k = ok[np.argmax(w(ev).mean(0)[ok])]; p = w(~ev)[:, k]; ch = (C["lead"][~ev][:, t, 0, k] >= 7).mean(); return k, far(~ev)[k], p, ch
for sc in ("base", "episodes_monitored_sites", "T_short", "monitored episodes + short run-up"):
    F, C = (M.simulate(cfg, sc, kind, np.arange(n)) for kind in ("fail", "creep")); yr = (1095. - 430) / 365; m = (~ev).sum()
    def add(name, t, w=None, share=None):
        k, fr, p, ch = score(F, C, t, .1); se = np.sqrt(p[2] * (1 - p[2]) / m)
        R.append(dict(scenario=sc, sensors=name, Kw=w, K=K[k], false_per_year=round(fr, 3), warned_7d=round(100 * p[2], 1), lo=round(100 * (p[2] - 1.96 * se), 1), hi=round(100 * (p[2] + 1.96 * se), 1), warned_1d=round(100 * p[0], 1), chance_7d=round(100 * ch, 1), installs_per_year=None if w is None else round(C["wn"][:, 0, Kw.index(w)].mean() / yr, 3), sensor_in_place=None if w is None else round(C["wt"][:, 0, Kw.index(w)].mean() / 665., 3)))
    add("satellites alone", 0); add("ground sensor on every slope", 1)
    for i, w in enumerate(Kw): add("satellites then ground", 2 + i, w)
    g = R[-1 - len(Kw)]["warned_7d"]
    for r in R[-len(Kw):]: r["same_number_of_sensors_placed_blindly"] = round(r["sensor_in_place"] * g, 1)
R = pd.DataFrame(R); R.to_csv(OUT + "/forecast_check.csv", index=False); print(R.to_string())
