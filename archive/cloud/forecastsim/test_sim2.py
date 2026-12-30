#!/usr/bin/env python3
"""Tests that must pass before a large run:  python test_sim2.py   (exit code 0 = all passed)"""
import copy
import csv
import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim2 as m  # noqa: E402

CFG = json.load(open(os.path.join(m.HERE, "settings_sim2.json")))
NC, NQ, NW = len(CFG["configs"]), len(CFG["cue_configs"]), len(CFG["Kw_grid"])
NAMES = [c["name"] for c in CFG["configs"]]
Ks = np.array(CFG["K_grid"])
QUIET = {"season_amp_max": 0.0, "episode_rate_per_yr": 0.0}


def noiseless(cfg):
    c = copy.deepcopy(cfg)
    for s in c["sensors"].values():
        s["sigma_mm"] = 0.0
        if "ot_sigma_mm" in s:
            s["ot_sigma_mm"] = 0.0
    return c


def raw_slope(v0=0.3, tf=np.inf, p=1.1, T=40.0, ref=1090.0, vis=1.0):
    P = np.array([v0, 0.0, 0.0, vis, vis, 0.7, 0.7, tf, p, T, ref, 0.0])
    return P, np.zeros((0, 8)), np.zeros((0, 3)), np.zeros((0, 2))


def one(cfg, sl, scenario="base", override=None, i=0):
    """Run one hand-made slope through every configuration."""
    a = m.compile_cfg(cfg, scenario, override)
    nt, nk = NC + NQ * NW, len(Ks)
    o = [np.zeros((nt, nk), np.uint8), np.zeros((nt, nk), np.float32), np.zeros((nt, 2, nk), np.float32),
         np.zeros((nt, 2, nk), np.uint8), np.full((nt, nk), np.inf), np.zeros((NQ, NW), np.uint8),
         np.zeros((NQ, NW), np.float32), np.full((NQ, NW), np.inf)]
    m.run_slope(*sl, m.h64("test"), i, *[a[k] for k in ("pr", "sens", "s_sen", "s_dt", "s_off", "s_geom", "s_tag", "c_st",
                "c_lat", "q_st", "q_lat", "q_dep", "g_sen", "g_lat", "g_tag", "Ks", "Kw")], *o)
    return dict(zip(m.OUT, o))


def test_constant_noiseless_creep_no_alarm():
    r = m.simulate(noiseless(CFG), "base", "creep", range(300), QUIET)
    assert Ks.min() > 1 and r["n"].sum() == 0 and r["wn"].sum() == 0
    return "300 slopes, all %d detector settings, lowest K = %.2f: 0 alarms, 0 watches" % (r["n"][0].size, Ks.min())


def test_invisible_no_satellite_warning():
    o = {"p_visible_both": 0.0, "p_visible_one": 0.0}
    r = m.simulate(CFG, "base", "fail", range(300), o)
    g = NAMES.index("Ground on every slope, daily")
    sat = [i for i in range(r["n"].shape[1]) if i != g]
    assert r["n"][:, sat].sum() == 0 and r["wn"].sum() == 0 and r["n"][:, g].sum() > 0
    return "0 satellite alarms and 0 deployments; ground-everywhere control still raises %d" % r["n"][:, g].sum()


def test_delay_shifts_lead_exactly():
    c = copy.deepcopy(CFG)
    base = m.simulate(c, "base", "fail", range(400))
    for q in c["configs"]:
        for s in q["streams"]:
            s["latency_d"] = s.get("latency_d", 0.05) + 2.0
    late = m.simulate(c, "base", "fail", range(400), {"warmup_d": CFG["base"]["warmup_d"] + 2.0})
    f0, f1 = base["first"][:, :NC], late["first"][:, :NC]
    tf = base["par"][:, 7][:, None, None]
    keep = np.isfinite(f0) & (f0 + 2.0 <= tf)
    assert keep.sum() > 1000 and np.allclose(f1[keep] - f0[keep], 2.0, atol=1e-9)
    assert not np.isfinite(f1[np.isfinite(f0) & (f0 + 2.0 > tf)]).any()          # shifted past the failure -> lost
    return "%d first alarms, each exactly 2.000 d later (warm-up moved with the delay)" % keep.sum()


def test_no_ground_alarm_before_install_plus_day():
    r = m.simulate(CFG, "episodes_monitored_sites", "fail", range(600), {"T_median_d": 200.0})
    step = CFG["base"]["ground_step_d"]
    gaps = []
    for q, c in enumerate(CFG["cue_configs"]):
        for w in range(NW):
            first = r["first"][:, NC + q * NW + w].min(1)
            ok = np.isfinite(first)
            gaps.append(first[ok] - r["wf"][ok, q, w] - c["deploy_d"])
    gaps = np.concatenate(gaps)
    need = 1.0 + step
    assert len(gaps) > 500 and gaps.min() >= need - 1e-6
    return "%d ground alarms; earliest %.4f d after installation (limit %.4f d)" % (len(gaps), gaps.min(), need)


def test_future_does_not_change_past_alarm():
    n = 0
    for i in range(60):
        P, ep, pu, st = m.draw_slope(m.h64("future"), i, True, m.compile_cfg(CFG, "base")["pr"])
        r0 = one(CFG, (P, ep, pu, st), i=i)
        for cut in (700.0, 900.0, 1060.0):
            st2 = np.array([[cut, 400.0], [cut + 11.0, 900.0]])                  # different motion after `cut`
            r1 = one(CFG, (P, ep, pu, st2), i=i)
            a, b = r0["first"], r1["first"]
            before = np.minimum(a, b) <= cut
            assert np.array_equal(a[before], b[before])
            assert np.array_equal(r0["wf"][r0["wf"] <= cut], r1["wf"][r0["wf"] <= cut])
            n += before.sum()
        P2 = P.copy()                                                            # slope removed earlier: past unchanged
        P2[7], P2[8], P2[9] = np.inf, P[8], P[9]
    # same history, one fails at tf and one is only cut off there
    P, ep, pu, st = raw_slope(v0=0.5, T=100.0, tf=1090.0)
    a = one(CFG, (P, ep, pu, st))["first"]
    P2 = P.copy()
    P2[10] = 1085.0                                                              # reference time used for scoring only
    assert np.array_equal(a, one(CFG, (P2, ep, pu, st))["first"])
    return "%d first alarms unchanged when the motion after the cut differs; scoring time has no influence" % n


def test_chunk_and_subset_independent():
    whole = m.simulate(CFG, "base", "creep", range(120))
    parts = [m.simulate(CFG, "base", "creep", x) for x in (range(0, 50), range(50, 57), range(57, 120))]
    order = m.simulate(CFG, "base", "creep", np.arange(120)[::-1])
    for k in whole:
        assert np.array_equal(whole[k], np.concatenate([p[k] for p in parts]), equal_nan=True), k
        assert np.array_equal(whole[k], order[k][::-1], equal_nan=True), k
    sub = copy.deepcopy(CFG)
    sub["scenarios"] = {"T_short": CFG["scenarios"]["T_short"]}                  # scenario subset
    sub["configs"] = [CFG["configs"][8], CFG["configs"][1]]                      # config subset, other order
    x, y = m.simulate(CFG, "T_short", "fail", range(80)), m.simulate(sub, "T_short", "fail", range(80))
    assert np.array_equal(x["lead"][:, [8, 1]], y["lead"][:, :2]) and np.array_equal(x["lead"][:, NC:], y["lead"][:, 2:])
    return "identical arrays for chunks 120 / 50+7+63 / reversed order, for one scenario alone and for reordered configs"


def test_onset_counts():
    pr = m.compile_cfg(CFG, "base")["pr"]

    def sm(ts, es, K=(2.0,)):
        k = len(K)
        o = [np.zeros(k, np.uint8), np.zeros(k, np.float32), np.zeros((2, k), np.float32), np.zeros((2, k), np.uint8),
             np.full(k, np.inf)]
        m.run_events(np.array(ts, float), np.array(es, float), np.array(K), 430.0, 1095.0, 1090.0, pr, *o)
        return o
    one_long = sm(np.arange(500, 700, 6), np.full(34, 5.0))
    assert one_long[0][0] == 1 and abs(one_long[1][0] - (198 + 30)) < 1e-3
    three = sm([500, 505, 600, 700, 706], [5, 5, 5, 5, 5])
    assert three[0][0] == 3 and abs(three[1][0] - (35 + 30 + 36)) < 1e-3
    # random events against an independent plain-Python version
    rng = np.random.default_rng(1)
    for _ in range(300):
        t = np.sort(rng.uniform(400, 1095, 60))
        e = rng.lognormal(0.3, 0.6, 60)
        o = sm(t, e, (1.5, 2.0, 3.0))
        for j, K in enumerate((1.5, 2.0, 3.0)):
            hits = [x for x, y in zip(t, e) if y >= K and x >= 430]
            runs = []
            for x in hits:
                if runs and x - runs[-1][1] <= 30:
                    runs[-1][1] = x
                else:
                    runs.append([x, x])
            assert o[0][j] == len(runs)
            assert abs(o[1][j] - sum(min(b + 30, 1095) - a for a, b in runs)) < 1e-2
            le = max([1090 - a for a, b in runs if 1000 <= a < 1090], default=0)
            assert abs(o[2][0, j] - le) < 1e-3
    return "one 198 d alarm = 1 onset; 3 excursions = 3 onsets; 900 random cases equal a separate implementation"


def test_analytic_lead():
    """Noise-free, near-continuous sensor: lead = T / (K-1)^(1/p). The detector's reference is the median velocity 400..30
    d earlier, which already holds a little acceleration; its exact size b = 1 + (T/tau_med)^p is put into the formula
    (K*b instead of K). For T = 1 d that term is under 0.4 % and the plain formula is tested too."""
    c = noiseless(CFG)
    c["configs"][0] = {"name": "x", "streams": [{"sensor": "ground", "revisit_d": 0.01, "geom": 0, "offset_d": 0,
                                                 "latency_d": 0.0}]}
    out, plain = [], []
    for p, T in ((1.1, 1.0), (1.1, 4.0), (0.8, 3.0), (1.6, 6.0)):
        r = one(c, raw_slope(tf=1090.0, p=p, T=T), override=QUIET)
        for j in np.flatnonzero((Ks > 2) & (Ks < 12)):
            got = 1090.0 - r["first"][0, j]
            b = 1 + (T / (got + 215.0)) ** p
            out.append(got - T / (Ks[j] * b - 1) ** (1 / p))
            if T == 1.0:
                plain.append(got - T / (Ks[j] - 1) ** (1 / p))
    assert np.abs(out).max() < 0.05 and np.abs(plain).max() < 0.05, (out, plain)
    return "simulated minus analytic lead: %.3f to %.3f d (%d cases); plain formula, T = 1 d: %.3f to %.3f d" % (
        min(out), max(out), len(out), min(plain), max(plain))


def test_displacement_matches_numeric_velocity():
    P, ep, pu, st = m.draw_slope(m.h64("d"), 5, True, m.compile_cfg(CFG, "episodes_monitored_sites")["pr"])
    t = np.linspace(0, P[7] - 5, 20001)
    d = np.array([m.disp(P, ep, pu, st, x) for x in t])
    v = P[0] * (1 + P[1] * np.sin(2 * np.pi * (t + P[2]) / 365) + (P[9] / (P[7] - t)) ** P[8])
    for p, Tp, R, td, ts, stop, start, _ in ep:
        x = ts + stop - t
        v += P[0] * np.where(t >= ts, R * np.exp(-np.maximum(t - ts, 0) / td), np.where(x < start, Tp * np.maximum(x, stop) ** -p, 0))
    num = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))])
    d = d - d[0]                                                                 # an episode may already be under way at t = 0
    err = np.abs(num - d).max() / d.max()
    assert err < 2e-3, err
    return "%d episodes plus run-up: largest relative difference %.1e" % (len(ep), err)


def test_noise_is_carried():
    """Still slope: S*K-floor must be a unit-free ratio with sd 1/2 for every sensor and season (floor = 2 sd)."""
    pr = m.compile_cfg(CFG, "base", {"max_span_pairs": 1})["pr"]
    sen = m.compile_cfg(CFG, "base")["sens"]
    res = []
    for s, dt in ((0, 12.0), (0, 1.0), (1, 12.0)):
        S = np.concatenate([m.observe(*raw_slope(v0=1e-6), sen[s], dt, 0.0, 0, m.h64("noise", i, s, dt), pr)[1]
                            for i in range(1500 if dt > 1 else 200)])
        sd = np.sqrt(np.mean(S ** 2))
        assert 0.45 < sd < 0.51, sd                                              # median baseline can only lower it
        res.append("%.3f" % sd)
    return "sd of span velocity / floor = %s (expected 0.5, slightly less where the baseline exceeds the floor)" % ", ".join(res)


def test_persistence_expires():
    c = noiseless(CFG)
    c["sensors"]["S1"]["snow_dropout"] = 1.0
    P, ep, pu, st = raw_slope(v0=0.2)
    pr = m.compile_cfg(c, "base")["pr"]
    t, S, E, B = m.observe(P, ep, pu, st, m.compile_cfg(c, "base")["sens"][0], 12.0, 0.0, 0, m.h64("x"), pr)
    gap = np.diff(t, prepend=-1e9)
    assert (gap[1:] > 100).any() and np.all(np.isinf(E[gap > 36])) and np.all(np.isfinite(E[gap <= 36]))
    return "evidence reset after each gap over 36 d (longest %d d)" % gap[1:].max()


def test_csv_round_trip():
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "a.csv")
        rows = [{"config": 'a, b "c"', "x": 1.5}, {"config": "S1 6 d + NISAR 12 d, NISAR delay 5 d", "x": 2.0, "y": ""}]
        m.write_csv(f, rows)
        back = list(csv.DictReader(open(f, newline="")))
        assert [r["config"] for r in back] == [r["config"] for r in rows] and float(back[1]["x"]) == 2.0
    assert any("," in n for n in NAMES)
    return "names with commas and quotes survive"


def test_random_numbers():
    s = np.array([m.key(m.h64("a"), 3, m.h64("b"))], np.uint64)
    z = np.array([m.gau(s) for _ in range(200000)])
    first = np.array([m.gau(np.array([m.key(m.h64("a"), i, m.h64("b"))], np.uint64)) for i in range(100000)])
    for x in (z, first):
        assert abs(x.mean()) < 0.012 and abs(x.std() - 1) < 0.01 and abs(np.corrcoef(x[1:], x[:-1])[0, 1]) < 0.012
    b = CFG["base"]                                                              # draws made inside the simulator
    pr = m.compile_cfg(CFG, "base")["pr"]
    sl = [m.draw_slope(m.h64("pop"), i, True, pr) for i in range(20000)]
    P = np.array([x[0] for x in sl])
    lv = (np.log(P[:, 0]) - np.log(b["v0_median_mm_d"])) / b["v0_sigma_ln"]
    lt = (np.log(P[:, 9]) - np.log(b["T_median_d"])) / b["T_sigma_ln"]
    a = 1 + 1 / P[:, 8]
    ne = np.array([(x[1][:, 4] < 1095).sum() for x in sl])
    both, vis = (P[:, 3] * P[:, 4]).mean(), (P[:, 3] + P[:, 4] > 0).mean()
    assert abs(np.median(lv)) < 0.03 and abs(np.percentile(lv, 84) - np.percentile(lv, 16) - 1.99) < 0.05
    assert abs(lt.mean()) < 0.03 and abs(lt.std() - 1) < 0.02 and abs(a.mean() - 2) < 0.01 and abs(a.std() - 0.2) < 0.01
    assert abs(ne.mean() - 0.9) < 0.03 and abs(both - 0.5) < 0.015 and abs(vis - 0.9) < 0.01
    assert np.abs(np.corrcoef(np.c_[lv, lt, a, P[:, 5], P[:, 2]].T) - np.eye(5)).max() < 0.03
    return "unit normal; 20000 simulated slopes match the priors (alpha %.3f+-%.3f, %.2f episodes in 3 yr, %.2f visible)" % (
        a.mean(), a.std(), ne.mean(), vis)


if __name__ == "__main__":
    bad = 0
    print("settings sha256", m.sha(os.path.join(m.HERE, "settings_sim2.json")))
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try:
                print("PASS %-46s %s" % (n, f()), flush=True)
            except Exception as e:                                               # noqa: BLE001 - report every failure
                bad += 1
                print("FAIL %-46s %s: %s" % (n, type(e).__name__, e), flush=True)
    print("%d failed" % bad)
    sys.exit(bad > 0)
