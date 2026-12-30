#!/usr/bin/env python3
"""Early-warning observation simulation for accelerating slopes (track `forecast`, step 3).

Self-contained: numpy only. Single process, single thread is enough.

    python sim.py --prior prior.json --out out --n-fail 20000 --n-creep 20000 --seed 20261223
    python sim.py --prior prior.json --out out_smoke --smoke          # under 10 s, also runs the analytic self-test

MODEL (all symbols in prior.json)
  Failing slope:   v(t) = v0 * season(t) + v0 * (T / tau)^p ,  tau = tf - t,  p = 1/(alpha-1)   (Voight, alpha > 1)
  Creeping slope:  v(t) = v0 * season(t) + sum over episodes of an acceleration that follows the SAME law towards a
                   virtual failure time, stops when the extra velocity reaches R * v0 and then decays exponentially.
                   This is the hard negative: until it stops, an episode is indistinguishable from a real run-up.
  Displacement is integrated analytically, so sensors sample it at their own acquisition times with no time grid.
OBSERVATION
  A stream = one sensor on one viewing geometry. Per pair of consecutive acquisitions: LOS displacement =
  true displacement * los + acquisition noise difference. Phase is lost when |LOS displacement| per pair exceeds
  grad_factor * wavelength / 4 (aliasing); above ot_min the pair is measured by offset tracking instead. In between
  the stream is blind; if use_alias_lower_bound the analyst still knows "at least the aliasing limit" outside the
  snow season. Seasonal dropouts (snow, monsoon) and geometry (layover/shadow) remove observations.
ALARM
  S_k = max over spans of 1, 2, 4 pairs (up to 48 d) of (velocity over the span) / max(baseline, noise floor);
  baseline = median pair velocity 400..30 days earlier; noise floor = 2 * pair noise / span.
  Alarm when S >= K on two consecutive usable pairs of one stream.
  A failing slope counts as warned L days ahead if an alarm is raised between tf-horizon and tf-L, latency included.
  False alarms = alarm onsets per creeping-slope-year (onsets closer than `refractory` days merge).
  K is swept; results are reported as curves and at fixed false-alarm rates so sensors compare fairly.
TWO TIER
  Satellite "watch" (S >= Kw on one pair) -> ground sensor installed deploy_days later -> "run" from the ground
  sensor (24 h velocity / satellite baseline >= Kr on two consecutive evaluations).
Slopes that fail with no tertiary creep at all are not simulated: multiply every warning probability by
(1 - f_sudden) afterwards.
"""
import argparse
import json
import os
import time

import numpy as np

YEAR = 365.0


# ---------------------------------------------------------------- population
def lognorm(rng, median, sigma, n):
    return median * np.exp(sigma * rng.standard_normal(n))


def draw_p(rng, pr, n):
    a = pr["alpha_mean"] + pr["alpha_sd"] * rng.standard_normal(n)
    a = np.clip(a, pr["alpha_min"], pr["alpha_max"])
    p = 1.0 / (a - 1.0)
    p[np.abs(p - 1.0) < 1e-3] = 1.001
    return p


def draw_common(rng, pr, n):
    pop = {}
    pop["v0"] = np.clip(lognorm(rng, pr["v0_median_mm_d"], pr["v0_sigma_ln"], n), 1e-4, 50.0)
    pop["sa"] = rng.uniform(0, pr["season_amp_max"], n)
    pop["doy0"] = rng.uniform(0, YEAR, n)
    u = rng.random(n)
    pv = pr["p_visible_both"], pr["p_visible_one"]
    pop["vis"] = np.stack([(u < pv[0]) | ((u >= pv[0]) & (u < pv[0] + pv[1])),
                           (u < pv[0]) | ((u >= pv[0] + pv[1]) & (u < pv[0] + 2 * pv[1]))], 1)
    pop["los"] = rng.uniform(pr["los_min"], pr["los_max"], (n, 2))
    return pop


def draw_failers(rng, pr, n, t_end):
    pop = draw_common(rng, pr, n)
    pop["tf"] = t_end - rng.uniform(0, 12, n)
    pop["p"] = draw_p(rng, pr, n)
    pop["T"] = lognorm(rng, pr["T_median_d"], pr["T_sigma_ln"], n)
    return pop


def draw_creepers(rng, pr, n, t_end):
    pop = draw_common(rng, pr, n)
    ne = rng.poisson(pr["episode_rate_per_yr"] * t_end / YEAR, n)
    m = max(int(ne.max()), 1)
    act = np.arange(m)[None, :] < ne[:, None]
    ep = {"act": act}
    ep["p"] = draw_p(rng, pr, n * m).reshape(n, m)
    ep["T"] = lognorm(rng, pr["T_median_d"], pr["T_sigma_ln"], n * m).reshape(n, m)
    ep["R"] = lognorm(rng, pr["episode_R_median"], pr["episode_R_sigma_ln"], n * m).reshape(n, m)
    ep["tdec"] = lognorm(rng, pr["episode_decay_median_d"], 0.7, n * m).reshape(n, m)
    ep["tstop"] = rng.uniform(0, t_end, (n, m))          # time of peak velocity
    pop["ep"] = ep
    return pop


# ---------------------------------------------------------------- true displacement (mm), analytic
def G(tau, tau0, p):
    """integral of u^-p from tau to tau0 (tau < tau0)."""
    return (tau ** (1 - p) - tau0 ** (1 - p)) / (p - 1)


def disp(pop, t):
    """True displacement at times t (nt,) for all slopes -> (n, nt)."""
    t = np.asarray(t, float)[None, :]
    v0 = pop["v0"][:, None]
    w = 2 * np.pi / YEAR
    ph = pop["doy0"][:, None]
    d = v0 * (t + pop["sa"][:, None] / w * (np.cos(w * ph) - np.cos(w * (t + ph))))
    if "tf" in pop:
        tf, p, T = pop["tf"][:, None], pop["p"][:, None], pop["T"][:, None]
        tau = np.maximum(tf - t, 1e-3)
        d = d + v0 * T ** p * G(tau, tf, p)
    else:
        ep = pop["ep"]
        for j in range(ep["act"].shape[1]):
            a = ep["act"][:, j]
            if not a.any():
                continue
            p, T, R = ep["p"][a, j][:, None], ep["T"][a, j][:, None], ep["R"][a, j][:, None]
            tdec, ts = ep["tdec"][a, j][:, None], ep["tstop"][a, j][:, None]
            tau_stop = T / R ** (1 / p)                     # extra velocity = R v0 at tau_stop
            tau_start = np.minimum(T / 0.05 ** (1 / p), tau_stop + 400.0)
            tfv = ts + tau_stop                              # virtual failure time
            tt = t
            tau = np.clip(tfv - tt, tau_stop, tau_start)
            rise = T ** p * G(tau, tau_start, p)
            dec = np.where(tt > ts, R * tdec * (1 - np.exp(-np.maximum(tt - ts, 0) / tdec)), 0.0)
            d[a] += pop["v0"][a][:, None] * (rise + dec)
    return d


# ---------------------------------------------------------------- observation
def season_flags(pop, t, pr):
    doy = (t[None, :] + pop["doy0"][:, None]) % YEAR
    s0, s1 = pr["snow_doy"]
    snow = (doy >= s0) | (doy < s1) if s0 > s1 else (doy >= s0) & (doy < s1)
    m0, m1 = pr["monsoon_doy"]
    mons = (doy >= m0) & (doy < m1)
    return snow, mons


def rolling_baseline(t, v, lo=400.0, hi=30.0, minvalid=4, every=1):
    n, nt = v.shape
    b = np.full((n, nt), np.nan)
    last = None
    for k in range(nt):
        if every > 1 and k % every and last is not None:
            b[:, k] = last
            continue
        i0, i1 = np.searchsorted(t, t[k] - lo), np.searchsorted(t, t[k] - hi)
        if i1 - i0 < minvalid:
            continue
        seg = v[:, i0:i1]
        cnt = np.isfinite(seg).sum(1)
        with np.errstate(all="ignore"):
            med = np.nanmedian(seg, 1)
        med[cnt < minvalid] = np.nan
        b[:, k] = med
        last = med
    return b


def persist2(S):
    """E_k = min(S_k, previous usable S) ; NaN where S_k unusable or no previous."""
    n, nt = S.shape
    E = np.full((n, nt), np.nan)
    prev = np.full(n, np.nan)
    for k in range(nt):
        s = S[:, k]
        ok = np.isfinite(s)
        E[ok, k] = np.minimum(s[ok], prev[ok])
        prev = np.where(ok, s, prev)
    return E


def observe(rng, pop, stream, sensors, pr, t_end):
    """One stream -> dict(t, S, E, b_true_units) ; S is NaN where no usable observation."""
    sen = sensors[stream["sensor"]]
    dt = stream["revisit_d"]
    geom = stream.get("geom", 0)
    t = np.arange(stream.get("offset_d", 0.0), t_end + 1e-9, dt)
    n = len(pop["v0"])
    D = disp(pop, t)
    ground = sen.get("ground", False)
    los = np.ones(n) if ground else pop["los"][:, geom]
    dtrue = np.diff(D, axis=1) * los[:, None]
    tk = t[1:]
    snow, mons = season_flags(pop, t, pr)
    sig = sen["sigma_mm"] / np.sqrt(2.0)
    e = rng.standard_normal((n, len(t))) * sig
    if not ground:
        e = e * np.where(mons, sen["monsoon_noise_factor"], 1.0)
    d = dtrue + e[:, 1:] - e[:, :-1]
    usable = np.ones((n, len(tk)), bool)
    if not ground:
        drop = (snow & (rng.random(snow.shape) < sen["snow_dropout"])) | \
               (mons & (rng.random(mons.shape) < sen["monsoon_dropout"]))
        usable &= ~(drop[:, 1:] | drop[:, :-1])
        lim = pr["grad_factor"] * sen["wavelength_mm"] / 4.0
        alias = np.abs(dtrue) > lim
        ot = np.abs(dtrue) >= sen["ot_min_mm"]
        d = np.where(ot, dtrue + rng.standard_normal(d.shape) * sen["ot_sigma_mm"], d)
        blind = alias & ~ot
        if pr["use_alias_lower_bound"]:
            d = np.where(blind, lim * np.sign(dtrue), d)
            usable &= ~(blind & snow[:, 1:])
        else:
            usable &= ~blind
        usable &= pop["vis"][:, geom][:, None]
    if "tf" in pop:
        usable &= tk[None, :] < pop["tf"][:, None]
    v = np.where(usable, d / dt, np.nan)
    every = max(1, int(round(10.0 / dt)))
    b = rolling_baseline(tk, v, every=every)
    # velocity over the last m pairs (m*dt <= 48 d): longer spans lower the noise floor, short ones react faster
    dz = np.where(usable, d, 0.0)
    cs = np.concatenate([np.zeros((n, 1)), np.cumsum(dz, axis=1)], axis=1)
    cu = np.concatenate([np.zeros((n, 1)), np.cumsum(usable, axis=1)], axis=1)
    S = np.full(v.shape, -np.inf)
    floor = 2.0 * sen["sigma_mm"] / dt
    for m in (1, 2, 4):
        if m > 1 and m * dt > 48:
            continue
        floor = 2.0 * sen["sigma_mm"] / (m * dt)
        vm = np.full(v.shape, np.nan)
        full = (cu[:, m:] - cu[:, :-m]) == m
        vm[:, m - 1:] = np.where(full, (cs[:, m:] - cs[:, :-m]) / (m * dt), np.nan)
        with np.errstate(all="ignore"):
            S = np.fmax(S, vm / np.maximum(b, floor))
    S[~np.isfinite(b) | ~np.isfinite(S)] = np.nan
    return {"t": tk, "S": S, "E": persist2(S), "b": np.maximum(b, floor) / los[:, None], "lat": sen["latency_d"]}


def merge(obs_list, key):
    t = np.concatenate([o["t"] + o["lat"] for o in obs_list])     # time the information is available
    X = np.concatenate([o[key] for o in obs_list], axis=1)
    o = np.argsort(t, kind="stable")
    return t[o], X[:, o]


# ---------------------------------------------------------------- metrics
def warn_max(t_avail, E, tf, lead, horizon):
    m = (t_avail[None, :] >= tf[:, None] - horizon) & (t_avail[None, :] <= tf[:, None] - lead)
    with np.errstate(all="ignore"):
        return np.nanmax(np.where(m & np.isfinite(E), E, -np.inf), axis=1)


def onsets(t_avail, E, K, t0, refractory):
    X = np.isfinite(E) & (E >= K) & (t_avail[None, :] >= t0)
    last = np.maximum.accumulate(np.where(X, t_avail[None, :], -1e9), axis=1)
    prev = np.concatenate([np.full((X.shape[0], 1), -1e9), last[:, :-1]], axis=1)
    return int((X & (t_avail[None, :] - prev > refractory)).sum())


def first_cross(t_avail, S, K, tmin):
    """first availability time with S >= K at or after tmin (per slope array) ; inf if none; also index."""
    X = np.isfinite(S) & (S >= K) & (t_avail[None, :] >= tmin[:, None])
    idx = np.argmax(X, axis=1)
    has = X.any(axis=1)
    return np.where(has, t_avail[idx], np.inf), idx, has


def ground_series(rng, pop, sen, t0, t1, step):
    """24 h trailing velocity (mm/day, true direction) on a ground sensor, evaluated every `step` days."""
    t = np.arange(t0, t1 + 1e-9, step)
    n = len(pop["v0"])
    v = (disp(pop, t) - disp(pop, t - 1.0)).astype(np.float32)
    v += (rng.standard_normal((n, len(t))) * sen["sigma_mm"]).astype(np.float32)
    return t, v


# ---------------------------------------------------------------- one scenario
def run_scenario(name, pr, cfg, n_fail, n_creep, seed, chunk, log):
    rng = np.random.default_rng(seed)
    t_end = pr["t_end_d"]
    warm = pr["warmup_d"]
    Ks = np.array(cfg["K_grid"])
    Kw = np.array(cfg["Kw_grid"])
    leads = cfg["leads_d"]
    H = pr["horizon_d"]
    sensors = cfg["sensors"]
    gs = sensors["ground"]
    res = {}
    for c in cfg["configs"]:
        res[c["name"]] = {"warn": np.zeros((len(leads), len(Ks))), "ons": np.zeros(len(Ks)), "nf": 0, "nc": 0}
    for c in cfg["cue_configs"]:
        res[c["name"]] = {"warn": np.zeros((len(Kw), len(leads), len(Ks))), "ons": np.zeros((len(Kw), len(Ks))),
                          "deploy": np.zeros(len(Kw)), "nf": 0, "nc": 0}
    yrs = (t_end - warm) / YEAR
    for kind, ntot in (("fail", n_fail), ("creep", n_creep)):
        done = 0
        while done < ntot:
            n = min(chunk, ntot - done)
            pop = draw_failers(rng, pr, n, t_end) if kind == "fail" else draw_creepers(rng, pr, n, t_end)
            cache = {}

            def get(stream):
                key = json.dumps(stream, sort_keys=True)
                if key not in cache:
                    cache[key] = observe(rng, pop, stream, sensors, pr, t_end)
                return cache[key]

            for c in cfg["configs"]:
                ol = [get(s) for s in c["streams"]]
                ta, E = merge(ol, "E")
                r = res[c["name"]]
                if kind == "fail":
                    for i, L in enumerate(leads):
                        M = warn_max(ta, E, pop["tf"], L, H)
                        r["warn"][i] += (M[:, None] >= Ks[None, :]).sum(0)
                    r["nf"] += n
                else:
                    for j, K in enumerate(Ks):
                        r["ons"][j] += onsets(ta, E, K, warm, pr["refractory_d"])
                    r["nc"] += n
            for c in cfg["cue_configs"]:
                ol = [get(s) for s in c["streams"]]
                ta, S = merge(ol, "S")
                _, B = merge(ol, "b")
                r = res[c["name"]]
                if kind == "fail":
                    tg, vg = ground_series(rng, pop, gs, t_end - H - 12, t_end, cfg["ground_step_fail_d"])
                    vg = np.where(tg[None, :] < pop["tf"][:, None], vg, np.nan)
                    for a, kw in enumerate(Kw):
                        tw, idx, has = first_cross(ta, S, kw, pop["tf"] - pr["watch_memory_d"])
                        inst = tw + c["deploy_d"]
                        base = B[np.arange(n), idx]
                        Sg = vg / base[:, None]
                        Eg = np.minimum(Sg, np.concatenate([np.full((n, 1), np.nan), Sg[:, :-1]], 1))
                        Eg = np.where((tg[None, :] >= inst[:, None]) & has[:, None], Eg, np.nan)
                        for i, L in enumerate(leads):
                            M = warn_max(tg + gs["latency_d"], Eg, pop["tf"], L, H)
                            r["warn"][a, i] += (M[:, None] >= Ks[None, :]).sum(0)
                    r["nf"] += n
                else:
                    tg, vg = ground_series(rng, pop, gs, warm, t_end, cfg["ground_step_creep_d"])
                    for a, kw in enumerate(Kw):
                        tw, idx, has = first_cross(ta, S, kw, np.full(n, warm))
                        inst = tw + c["deploy_d"]
                        base = B[np.arange(n), idx]
                        Sg = vg / base[:, None]
                        Eg = np.minimum(Sg, np.concatenate([np.full((n, 1), np.nan), Sg[:, :-1]], 1))
                        Eg = np.where((tg[None, :] >= inst[:, None]) & has[:, None], Eg, np.nan)
                        for j, K in enumerate(Ks):
                            r["ons"][a, j] += onsets(tg, Eg, K, warm, pr["refractory_d"])
                        r["deploy"][a] += has.sum()
                    r["nc"] += n
            done += n
            log("  %s %s %d/%d" % (name, kind, done, ntot))
    out = []
    for cname, r in res.items():
        if r["warn"].ndim == 2:
            for j, K in enumerate(Ks):
                row = {"scenario": name, "config": cname, "Kw": "", "K": float(K),
                       "far_per_slope_yr": r["ons"][j] / max(r["nc"] * yrs, 1e-9), "deploy_per_slope_yr": ""}
                for i, L in enumerate(leads):
                    row["p_warn_%gd" % L] = r["warn"][i, j] / max(r["nf"], 1)
                out.append(row)
        else:
            for a, kw in enumerate(Kw):
                for j, K in enumerate(Ks):
                    row = {"scenario": name, "config": cname, "Kw": float(kw), "K": float(K),
                           "far_per_slope_yr": r["ons"][a, j] / max(r["nc"] * yrs, 1e-9),
                           "deploy_per_slope_yr": r["deploy"][a] / max(r["nc"] * yrs, 1e-9)}
                    for i, L in enumerate(leads):
                        row["p_warn_%gd" % L] = r["warn"][a, i, j] / max(r["nf"], 1)
                    out.append(row)
    return out


def summarise(rows, targets, leads):
    """Per scenario/config: best warning probability at false-alarm rate <= target (for cue configs best over Kw)."""
    groups = {}
    for r in rows:
        groups.setdefault((r["scenario"], r["config"]), []).append(r)
    out = []
    for (sc, cf), rs in groups.items():
        for tg in targets:
            ok = [r for r in rs if r["far_per_slope_yr"] <= tg]
            row = {"scenario": sc, "config": cf, "far_target_per_slope_yr": tg}
            for L in leads:
                k = "p_warn_%gd" % L
                if ok:
                    b = max(ok, key=lambda r: r[k])
                    row[k] = round(b[k], 4)
                    row["K_at_%gd" % L] = b["K"]
                    row["Kw_at_%gd" % L] = b["Kw"]
                else:
                    row[k] = 0.0
                    row["K_at_%gd" % L] = ""
                    row["Kw_at_%gd" % L] = ""
            out.append(row)
    return out


def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path + ".part", "w") as f:
        f.write(",".join(keys) + "\n")
        for r in rows:
            f.write(",".join(("%.6g" % r[k]) if isinstance(r.get(k), float) else str(r.get(k, "")) for k in keys) + "\n")
    os.replace(path + ".part", path)


def selftest():
    """Noise-free continuous observation must give lead = T / (K-1)^(1/p) (ratio to background, no season)."""
    pop = {"v0": np.array([0.3]), "sa": np.array([0.0]), "doy0": np.array([0.0]), "tf": np.array([1000.0]),
           "p": np.array([1.0 / (1.9 - 1)]), "T": np.array([40.0])}
    t = np.arange(900.0, 999.99, 0.01)
    v = np.diff(disp(pop, t))[0] / 0.01
    K = 8.0
    k = np.argmax(v / 0.3 >= K)
    lead = 1000.0 - t[k]
    expect = 40.0 / (K - 1) ** (1 / pop["p"][0])
    assert abs(lead - expect) < 0.05, (lead, expect)
    # creeping episode peaks at (1 + R) * v0 and total displacement is finite and increasing
    cp = {"v0": np.array([0.3]), "sa": np.array([0.0]), "doy0": np.array([0.0]),
          "ep": {"act": np.array([[True]]), "p": np.array([[1.2]]), "T": np.array([[40.0]]), "R": np.array([[9.0]]),
                 "tdec": np.array([[20.0]]), "tstop": np.array([[500.0]])}}
    t = np.arange(0.0, 1000.0, 0.05)
    v = np.diff(disp(cp, t))[0] / 0.05
    assert abs(v.max() / 0.3 - 10.0) < 0.2, v.max() / 0.3
    assert v.min() > 0.29
    return "selftest ok: lead %.2f d (analytic %.2f d), episode peak ratio %.2f" % (lead, expect, v.max() / 0.3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prior", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "prior.json"))
    ap.add_argument("--out", default="out")
    ap.add_argument("--n-fail", type=int, default=20000)
    ap.add_argument("--n-creep", type=int, default=20000)
    ap.add_argument("--chunk", type=int, default=500)
    ap.add_argument("--seed", type=int, default=20261223)
    ap.add_argument("--scenarios", default="all", help="comma list of scenario names from prior.json, or all")
    ap.add_argument("--smoke", action="store_true", help="tiny run + self-test, under 10 s")
    a = ap.parse_args()
    cfg = json.load(open(a.prior))
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    log = lambda s: print("[%6.1f s] %s" % (time.time() - t0, s), flush=True)
    names = list(cfg["scenarios"]) if a.scenarios == "all" else a.scenarios.split(",")
    if a.smoke:
        log(selftest())
        a.n_fail, a.n_creep, a.chunk, names = 60, 60, 60, names[:1]
    allrows = []
    for i, name in enumerate(names):
        done_path = os.path.join(a.out, "curves_%s.csv" % name)
        pr = dict(cfg["base"])
        pr.update(cfg["scenarios"][name])
        if os.path.exists(done_path) and not a.smoke:
            log("skip %s (already done)" % name)
            import csv
            rows = []
            for r in csv.DictReader(open(done_path)):
                rows.append({k: (float(v) if k not in ("scenario", "config") and v != "" else v) for k, v in r.items()})
        else:
            rows = run_scenario(name, pr, cfg, a.n_fail, a.n_creep, a.seed + 1000 * i, a.chunk, log)
            write_csv(done_path, rows)
        allrows += rows
        summ = summarise(allrows, cfg["far_targets_per_slope_yr"], cfg["leads_d"])
        write_csv(os.path.join(a.out, "summary.csv"), summ)
        log("scenario %s done" % name)
    json.dump({"args": vars(a), "seconds": time.time() - t0, "numpy": np.__version__},
              open(os.path.join(a.out, "run_info.json"), "w"), indent=1)
    log("finished")


if __name__ == "__main__":
    main()
