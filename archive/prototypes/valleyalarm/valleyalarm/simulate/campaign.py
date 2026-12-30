"""All simulated curves in one go. Everything written by this file is SIMULATED and says so in its first line."""
from __future__ import annotations

import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .. import stats
from ..config import load_network, load_rule, rule_for
from ..replay import fast_run, features_from_arrays
from . import experiments as X

VOLUMES = (3, 10, 30, 100, 300)                 # million m3
OUTAGE_RATES = (0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0)        # per site and day, ASSUMED
SPEED_FACTORS = (0.25, 0.4, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 3.0, 4.0)


def write_csv(path, rows, note):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        f.write("# " + note + "\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return list(csv.DictReader(q for q in lines if not q.startswith("#")))


def summarise(rows, by):
    """One line per group: counts first, then shares with 95 % intervals."""
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in by)].append(r)
    out = []
    for key, q in g.items():
        n, hit = len(q), [r for r in q if r["found"]]
        k, late = len(hit), sum(not r["in_time"] for r in hit)
        lo, hi = stats.share_interval(n - k, n)
        d, e = [r["delay_s"] for r in hit], [r["error_km"] for r in hit]
        med = lambda v, p=50: round(float(np.percentile(v, p)), 1) if v else None  # noqa: E731
        out.append(dict(zip(by, key), n=n, found=k, missed_share=round(1 - k / n, 3), missed_lo=round(lo, 3), missed_hi=round(hi, 3), found_but_after_180s=late,
                        median_delay_s=med(d), p90_delay_s=med(d, 90), median_error_km=med(e), p90_error_km=med(e, 90),
                        truth_inside_r90=sum(bool(r["inside_r90"]) for r in hit), withdrawn=sum(r["withdrawn"] for r in hit)))
    return out


# ---- jobs for worker processes ------------------------------------------------------------------------------------------
def _trial(a):
    net, group, volume, seed, kw = a
    return dict(group, **X.trial(load_network(net), load_rule(), volume, seed, **kw))


def _day(a):
    net, seed = a
    net, rule = load_network(net), load_rule()
    t0 = 1.8e9
    F = features_from_arrays(X.quiet_day(net, seed), X.FS, t0, rule)
    L = [r for r in fast_run(net, rule_for(net, rule), F, t0, t0 + 86400).recorder.rows if r["action"] == "LEVEL1"]
    return dict(day=seed, station_months=stats.station_months(F), level1=len(L), sweep=sweep(net, rule, F, t0, t0 + 86400))


def sweep(net, rule, F, t0, t1):
    """Alarms for other index and force limits, from one pass. Used on simulated and on real background."""
    rows = X.judgements(net, rule, F, t0, t1)
    return {k: len(X.alarms_from(rows, r)) for k, r in X.limits(rule_for(net, rule))}


def _speed(a):
    net, k, factor, seed = a
    net, rule = load_network(net), load_rule()
    if k not in _CASES:
        _CASES[k] = X.valley_cases(net, rule, k + 1)[k]
    return X.valley_trial(net, rule, _CASES[k], factor, seed)


_CASES = {}


def _silence(a):
    net, rate, n, shaking = a
    r = X.silence_by_chance(load_network(net), load_rule(), "TRISHULI", rate, n, seed=5, shaking=shaking)
    lo, hi = stats.share_interval(r["agree"], n)
    return dict(r, agree_share=r["agree"] / n, lo=round(lo, 5), hi=round(hi, 5), site_cut_by_quake=shaking[0] if shaking else 0, mean_delay_min=shaking[1] / 60 if shaking else "")


def rate_rows(days):
    """False alarms per station-month for every setting of the sweep."""
    sm = sum(d["station_months"] for d in days)
    out = []
    for key in days[0]["sweep"]:
        k = sum(d["sweep"][key] for d in days)
        lo, hi = stats.rate_interval(k, sm)
        out.append(dict(limit=key[0], value=key[1], level1=k, station_months=round(sm, 2), per_station_month=round(k / sm, 4), lo=round(lo, 4), hi=round(hi, 4)))
    return out


def found_rows(trials, by=("volume_mm3",)):
    """Found and planted at every limit of the sweep."""
    g = defaultdict(list)
    for t in trials:
        for (limit, v), hit in t["sweep"].items():
            g[tuple(t[k] for k in by) + (limit, v)].append(hit)
    out = []
    for key, q in g.items():
        lo, hi = stats.share_interval(len(q) - sum(q), len(q))
        out.append(dict(zip((*by, "limit", "value"), key), n=len(q), found=sum(q), missed_share=round(1 - sum(q) / len(q), 3), missed_lo=round(lo, 3), missed_hi=round(hi, 3)))
    return out


def run(out, trials=100, days=60, workers=4, net="hypothetical8", say=print):
    out, rule = Path(out), load_rule()
    note = f"SIMULATED sources, SIMULATED background, INVENTED network {net}. Rule {rule.raw['name']} {rule.sha256[:16]}. "
    n = trials
    jobs = [(net, dict(test="size"), v, 110_000 + i, dict(sweep=True)) for v in VOLUMES for i in range(n)]
    jobs += [(net, dict(test="distance"), 100, 210_000 + i, dict(radius_km=260.0)) for i in range(4 * n)]
    jobs += [(net, dict(test="noise", setting=f), 100, 310_000 + i, dict(noise_factor=f)) for f in (1.0, 3.0, 10.0, 30.0) for i in range(n)]
    jobs += [(net, dict(test="stations lost", setting=k), 100, 410_000 + i, dict(dead=k)) for k in range(0, 7) for i in range(n)]
    jobs += [(net, dict(test="clock error s", setting=c), 100, 510_000 + i, dict(clock_s=float(c))) for c in (0, 2, 5, 10, 20, 60) for i in range(n)]
    jobs += [(net, dict(test="data missing", setting=g), 100, 610_000 + i, dict(gap_share=g)) for g in (0.0, 0.02, 0.05, 0.1, 0.2) for i in range(n)]
    jobs += [(net, dict(test=f"second {k}", setting=t), 100, 710_000 + i, dict(second=(k, float(t)))) for k in ("slide", "quake") for t in (0, 30, 60, 120, 300, 600) for i in range(n)]
    with ProcessPoolExecutor(workers) as ex:
        T = list(ex.map(_trial, jobs, chunksize=8))
        say(f"{len(T)} planted collapses done")
        cols = ["test", "setting", "seed", "volume_mm3", "true_log_force", "third_station_km", "stations", "found", "in_time", "delay_s", "error_km", "r90_km", "inside_r90", "index",
                "log_force", "withdrawn", "alarms", "separate", "reason"]
        write_csv(out / "trials.csv", [{c: t.get(c, "") for c in cols} for t in T], note + "One line per planted collapse.")
        write_csv(out / "miss_by_size.csv", summarise([t for t in T if t["test"] == "size"], ["volume_mm3"]), note + "Collapse near one of the two valleys.")
        write_csv(out / "miss_curve.csv", found_rows([t for t in T if t["test"] == "size"]), note + "One limit changed at a time.")
        D = [dict(t, ring_km=int(min(t["third_station_km"], 299) // 50 * 50)) for t in T if t["test"] == "distance"]
        write_csv(out / "miss_by_distance.csv", sorted(summarise(D, ["ring_km"]), key=lambda r: r["ring_km"]), note + "100 million m3, anywhere within 260 km. ring_km: distance to the third nearest station, start of a 50 km ring.")
        st = [t for t in T if t["test"] not in ("size", "distance")]
        write_csv(out / "stress.csv", summarise(st, ["test", "setting"]), note + "100 million m3.")
        two = [t for t in T if t["test"] == "second slide"]
        rows = []
        for v in sorted({t["setting"] for t in two}):
            q = [t for t in two if t["setting"] == v]
            rows.append(dict(seconds_apart=v, n=len(q), any_alarm=sum(t["alarms"] > 0 for t in q), one_alarm_each=sum(t["separate"] for t in q)))
        write_csv(out / "two_slides.csv", rows, note + "Two collapses of 100 million m3 in the region.")
        V = list(ex.map(_speed, [(net, k, f, 100 + i) for k in range(4) for f in SPEED_FACTORS for i in range(max(2, n // 10))], chunksize=5))
        write_csv(out / "flow_speed.csv", speed_rows(V), note + "True travel time = factor x table time. window: share of places where the true arrival fell inside the announced range.")
        say("flow speeds done")
        Q = list(ex.map(_silence, [(net, r, 40 * n, None) for r in OUTAGE_RATES] + [(net, 0.1, 20 * n, (q, 60.0 * m)) for q in (0.2, 0.5) for m in (1, 5, 15, 60, 240)]))
        write_csv(out / "silence_by_chance.csv", Q, note + "A false level 1 and no flow. Outage rates, one hour mean outage and earthquake damage are ASSUMED.")
        say("second key done")
        B = list(ex.map(_day, [(net, 5000 + d) for d in range(days)]))
    k, sm = sum(d["level1"] for d in B), sum(d["station_months"] for d in B)
    lo, hi = stats.rate_interval(k, sm)
    write_csv(out / "false_alarms.csv", [dict(days=days, station_months=round(sm, 2), false_level1=k, per_station_month=round(k / sm, 4), lo=round(lo, 4), hi=round(hi, 4))],
              note + "Earthquake, glitch and traffic rates ASSUMED. Real rates are in the folders of real recordings.")
    write_csv(out / "false_alarm_curve.csv", rate_rows(B), note + "One limit changed at a time.")
    say(f"{days} simulated days without a collapse: {k} false level 1 in {sm:.1f} station-months")
    return T


def speed_rows(V):
    out = []
    for f in sorted({v["speed_factor"] for v in V}):
        q = [v for v in V if v["speed_factor"] == f]
        w1, w2 = [v["window1"] for v in q if v["window1"] is not None], [v["window2"] for v in q if v["window2"] is not None]
        t = [v["wait_s"] for v in q if v["true_signal"]]
        out.append(dict(speed_factor=f, n=len(q), level2=sum(v["level2"] for v in q), level2_from_flow=sum(bool(v["true_signal"]) for v in q),
                        by_silence=sum(v["key"] == "silence" for v in q), median_wait_s=round(float(np.median(t)), 1) if t else None,
                        window_level1=round(float(np.mean(w1)), 3) if w1 else None, window_level2=round(float(np.mean(w2)), 3) if w2 else None))
    return out
