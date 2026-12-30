"""Tests on REAL recordings. Needs ObsPy and archives downloaded with scripts/fetch_archive.py and fetch_events.py.

    background NET YEAR MONTH...   false level 1 per station-month, and the same for other limits
    plant      NET YEAR MONTH...   SIMULATED collapses added to randomly chosen REAL background
    events     slide|quake dev|held  known landslides and earthquakes, one after the other

Everything uses the rule file as it is. Results go to --out.
"""
from __future__ import annotations

import argparse
import calendar
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from valleyalarm import stats
from valleyalarm.config import Network, Station, load_network, load_rule, rule_for
from valleyalarm.features import StationFeatures
from valleyalarm.geo import dist_km
from valleyalarm.replay import fast_run, features_from_archive, read_day, set_arrival
from valleyalarm.simulate import campaign as C
from valleyalarm.simulate import experiments as X

FS, BEFORE, AFTER = 20, 6400, 1600          # planted windows: 20 Hz, seconds before and after the collapse


def month(y, m):
    t = datetime(y, m, 1, tzinfo=timezone.utc).timestamp()
    return t, t + calendar.monthrange(y, m)[1] * 86400


# ---- false alarms -------------------------------------------------------------------------------------------------------
def _features(a):
    root, net, i, t0, t1 = a
    n = load_network(net)
    n.stations = [n.stations[i]]
    return features_from_archive(root, n, load_rule(), t0, t1)


def _run(a):
    net, F, t0, t1, a0, a1 = a
    n, rule = load_network(net), load_rule()
    rows = fast_run(n, rule_for(n, rule), F, a0, a1, simulated=False).recorder.rows
    return [r for r in rows if r["action"] in ("LEVEL1", "CANCEL")], C.sweep(n, rule, F, a0, a1)


def background(root, net, y, m, ex, parts=4):
    t0, t1 = month(y, m)
    F = {}
    for f in ex.map(_features, [(root, net, i, t0, t1) for i in range(len(load_network(net).stations))]):
        F.update(f)
    cut = t0 + np.round(np.linspace(0, (t1 - t0) / 86400, parts + 1)) * 86400
    O = list(ex.map(_run, [(net, F, t0, t1, a, b) for a, b in zip(cut[:-1], cut[1:])]))
    per = {c: round(stats.station_months({c: f}), 3) for c, f in F.items()}
    day = dict(station_months=stats.station_months(F), sweep={k: sum(o[1][k] for o in O) for k in O[0][1]})
    return [r for o in O for r in o[0]], day, per


def alarm_line(r):
    p = r["position"]
    return dict(time=r["time"], incident=r["incident"], start=datetime.fromtimestamp(r["t0"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), lat=p["lat"], lon=p["lon"],
                r90_km=p["r90_km"], log_force=p["log_force"], ml_hf=p["ml_hf"], index=p["index"], n_lp=p["n_lp"], n_hf=p["n_hf"])


# ---- simulated collapses in real background ---------------------------------------------------------------------------------
def window(root, net, t):
    """BEFORE + AFTER seconds of every station at 20 Hz in m/s, NaN where data are missing."""
    from scipy.signal import resample_poly
    n, out = BEFORE + AFTER, {}
    day = np.floor(t / 86400) * 86400
    for s in net.stations:
        z = np.full(n * FS, np.nan)
        for start, fs, x in read_day(root, s, day):
            a, b = max(0, int(np.ceil((t - start) * fs))), min(len(x), int((t + n - start) * fs))
            if b - a < 60 * fs:
                continue
            y, q = np.asarray(x[a:b], float), int(round(fs / FS))
            y = resample_poly(y - y.mean(), 1, q) + y.mean() if q > 1 else y
            k = int(round((start + a / fs - t) * FS))
            y = y[:n * FS - k]
            z[k:k + y.size] = y
        out[s.code] = z
    return out


def _plant(a):
    """All sizes in one window, so that its files are read once."""
    root, name, t, k, seed = a
    net, rule = load_network(name), load_rule()
    b = dict(t0=t, fs=float(FS), t_event=float(BEFORE), x=window(root, net, t))
    alive = sum(np.isfinite(v[(BEFORE - 1200) * FS:(BEFORE + 300) * FS]).mean() > 0.5 for v in b["x"].values())
    when = datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [dict(X.trial(net, rule, v, 1000 * i + k + 100_000 * seed, background=b, sweep=True), network=name, window=when, stations=alive) for i, v in enumerate(C.VOLUMES)]


def windows(months, n, seed):
    rng, out = np.random.default_rng(seed), []
    for _ in range(n):
        y, m = months[rng.integers(len(months))]
        t0, t1 = month(y, m)
        out.append(t0 + rng.integers(0, int((t1 - t0) / 86400)) * 86400 + np.round(rng.uniform(0, 86400 - BEFORE - AFTER)))
    return out


# ---- known events ------------------------------------------------------------------------------------------------------------
def _event(a):
    folder, m, seed = a
    import obspy
    rule, F = load_rule(), {}
    st = obspy.read(str(Path(folder) / f"{m['kind']}_{m['id']}.mseed"))
    for s in m["stations"]:
        f = None
        for tr in sorted(st.select(id=s["code"]), key=lambda t: t.stats.starttime):
            if tr.stats.sampling_rate < FS:
                continue
            f = f or StationFeatures(tr.stats.sampling_rate, rule.features)
            f.push(tr.stats.starttime.timestamp, tr.data / s["scale"])
        if f is not None and len(f) > 900:
            set_arrival(f, X.PACKET_S, X.LATENCY_S)
            F[s["code"]] = f
        if len(F) == 8:
            break
    if len(F) < 3:
        return dict(id=m["id"], magnitude=m["mag"], stations=len(F), found="", reason="fewer than three stations")
    # the watched region is centred up to 45 / 80 km away from the event, so that its centre is no hint
    rng = np.random.default_rng([seed, sum(map(ord, m["id"]))])
    sd = {s["code"]: s for s in m["stations"]}
    net = Network(m["id"], True, (m["lat"] + rng.uniform(-.4, .4), m["lon"] + rng.uniform(-.8, .8)), 200, [Station(k, sd[k]["lat"], sd[k]["lon"], sd[k]["scale"]) for k in F])
    t = datetime.fromisoformat(m["time"].replace("Z", "+00:00")).timestamp()
    e = fast_run(net, rule_for(net, rule), F, t - 1500, t + 880, simulated=False)
    d = [float(dist_km(m["lat"], m["lon"], s.lat, s.lon)) for s in net.stations]
    o = X.outcome(e.recorder.rows, dict(t=t, lat=m["lat"], lon=m["lon"]))
    late = [r for r in e.recorder.rows if r["action"] == "LEVEL1" and r["now"] >= t and not o["found"]]
    return dict(id=m["id"], magnitude=m["mag"], stations=len(F), nearest_km=round(min(d)), third_km=round(sorted(d)[2]), **o, later_level1_s=round(late[0]["now"] - t) if late else "")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["background", "plant", "events"])
    p.add_argument("name")
    p.add_argument("more", nargs="+", help="YEAR MONTH [MONTH ...] or the set")
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("-n", type=int, default=60, help="planted collapses per size")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    rule, out = load_rule(), Path(a.out)
    tag = f"Rule {rule.raw['name']} {rule.sha256[:16]}. "
    with ProcessPoolExecutor(a.workers) as ex:
        if a.what == "events":
            M = [json.loads(q.read_text()) for q in sorted(Path(a.data).glob("*.json"))]
            M = [m for m in M if m["kind"] == a.name and m["set"] == a.more[0]]
            R = list(ex.map(_event, [(a.data, m, a.seed) for m in M]))
            cols = ["id", "magnitude", "stations", "nearest_km", "third_km", "found", "in_time", "delay_s", "error_km", "r90_km", "index", "log_force", "withdrawn", "later_level1_s", "reason"]
            C.write_csv(out / f"{a.name}s_{a.more[0]}.csv", [{c: r.get(c, "") for c in cols} for r in R], f"REAL recordings of known {a.name}s. " + tag)
            ok = [r for r in R if r["found"] != ""]
            print(f"{a.name} {a.more[0]}: level 1 for {sum(r['found'] for r in ok)} of {len(ok)}")
            return
        y, months = int(a.more[0]), [int(m) for m in a.more[1:]]
        if a.what == "background":
            days, lines, use = [], [], []
            for m in months:
                rows, day, per = background(a.data, a.name, y, m, ex)
                days.append(day)
                gone = {r["incident"] for r in rows if r["action"] == "CANCEL"}
                lines += [dict(alarm_line(r), withdrawn=r["incident"] in gone) for r in rows if r["action"] == "LEVEL1"]
                use += [dict(month=f"{y}-{m:02d}", station=c, station_months=v) for c, v in per.items()]
                print(a.name, y, m, "station-months %.2f" % day["station_months"], "level 1:", sum(r["action"] == "LEVEL1" for r in rows), flush=True)
            head = f"REAL recordings, network {a.name}, {y} months {months}. " + tag
            stem = f"{a.name}_{y}_{'-'.join(f'{m:02d}' for m in months)}"
            C.write_csv(out / f"{stem}_level1.csv", lines or [dict(time="none")], head + "Every level 1, true or false.")
            C.write_csv(out / f"{stem}_curve.csv", C.rate_rows(days), head + "All level 1, true ones included. One limit changed at a time.")
            C.write_csv(out / f"{stem}_uptime.csv", use, head)
        else:
            T = windows([(y, m) for m in months], a.n, a.seed)
            R = [r for q in ex.map(_plant, [(a.data, a.name, t, k, a.seed) for k, t in enumerate(T)]) for r in q]
            head = f"SIMULATED collapses added to REAL background, network {a.name}, {y} months {months}. " + tag
            stem = f"{a.name}_{y}_{'-'.join(f'{m:02d}' for m in months)}"
            cols = ["window", "volume_mm3", "seed", "stations", "true_log_force", "found", "in_time", "delay_s", "error_km", "r90_km", "inside_r90", "index", "log_force", "withdrawn", "reason"]
            C.write_csv(out / f"{stem}_trials.csv", [{c: r.get(c, "") for c in cols} for r in R], head)
            C.write_csv(out / f"{stem}_miss_curve.csv", C.found_rows(R), head + "One limit changed at a time.")
            S = C.summarise(R, ["volume_mm3"])
            C.write_csv(out / f"{stem}_miss.csv", S, head)
            for r in S:
                print(a.name, r["volume_mm3"], "million m3: found", r["found"], "of", r["n"], "median delay", r["median_delay_s"])


if __name__ == "__main__":
    main()
