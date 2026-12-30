"""Test bench: plant events, run the engine, count. Nothing here is used by the engine itself.

"Found" always means: level 1 within 300 s of the collapse, with a start time within 120 s of the true one.
Shares and rates are written with their denominators.
"""
from __future__ import annotations

from collections import OrderedDict

import numpy as np

from ..arrivals import table_minutes
from ..config import load_places, rule_for
from ..engine import ValleyRow
from ..features import StationFeatures
from ..geo import dist_km
from ..replay import _FastEngine, fast_run, set_arrival
from ..valley import Site, silence_key
from . import scenario
from . import sources as S

FS = 20.0
FOUND_S, IN_TIME_S = 300, 180
LATENCY_S, PACKET_S = 5.0, 5.0
SWEEP_INDEX = (-0.5, -0.75, -1.0, -1.25, -1.5, -1.75, -2.0, -2.5, -3.0)
SWEEP_FORCE = (10.0, 10.25, 10.5, 10.75, 11.0, 11.25, 11.5)

# Median background (long period, short period; nm/s) measured at 18 real stations in and around Nepal, 2003, 2015 and
# 2026, development months only. Simulated stations draw from this list.
MEASURED_LEVELS = [(6, 117), (6, 5761), (6, 288), (6, 77), (4, 60), (6, 39), (7, 131), (212, 17), (10, 1587), (7, 32), (12, 39), (7, 238),
                   (6, 94), (26, 3), (9, 5), (5, 3), (126, 17), (16, 15)]


def draw_levels(net, rng, factor=1.0):
    k = rng.integers(0, len(MEASURED_LEVELS), len(net.stations))
    return {s.code: tuple(factor * v for v in MEASURED_LEVELS[i]) for s, i in zip(net.stations, k)}


# ---- one collapse -------------------------------------------------------------------------------------------------
def _somewhere(net, rng, radius_km):
    """Near one of the watched valleys, or anywhere within radius_km of the centre."""
    if radius_km is None:
        z = net.zones[rng.integers(len(net.zones))]
        return z.lat + rng.normal(0, 0.1), z.lon + rng.normal(0, 0.1)
    r, a = radius_km * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
    return net.centre[0] + r * np.cos(a) / 111.19, net.centre[1] + r * np.sin(a) / 111.19 / np.cos(np.radians(net.centre[0]))


def plant(background, net, volume_mm3, rng, radius_km=None, extra=()):
    """Add a simulated collapse to a background (dict t0, fs, t_event, x: code -> m/s). Returns new traces and the truth."""
    src = S.landslide(volume_mm3 * 1e6, rng)
    lat, lon = _somewhere(net, rng, radius_km)
    fs, out = background["fs"], {}
    events = [scenario.Event(background["t_event"], src, lat, lon), *extra]
    for s in net.stations:
        x = np.array(background["x"][s.code], float)
        for ev in events:
            i = int(round(ev.t * fs))
            y = scenario.signal(ev, s.lat, s.lon, net, int(fs), rng)[:max(0, x.size - i)]
            x[i:i + y.size] += y
        out[s.code] = x
    return out, dict(lat=lat, lon=lon, t=background["t0"] + background["t_event"], volume=volume_mm3, log_force=float(np.log10(src.f_max)))


def simulated_background(net, rng, n_s=3400, t_event=2400.0, noise_factor=1.0):
    return dict(t0=1.8e9, fs=FS, t_event=t_event, x=scenario.traces(net, n_s, FS, [], rng, levels=draw_levels(net, rng, noise_factor)))


def _features(x, fs, t0, rule, net, rng, dead, clock_s, gap_share):
    codes = list(x)
    lost = set(rng.choice(codes, dead, replace=False)) if dead else set()
    out = {}
    for c in codes:
        err = float(rng.normal(0, clock_s)) if clock_s else 0.0
        if c in lost or err - LATENCY_S > 2.0:      # the engine shuts out clocks that run ahead of ours
            continue
        d = x[c].copy()
        if gap_share:                               # gaps of 10-120 s until the wanted share is missing
            while np.isnan(d).mean() < gap_share:
                i = int(rng.integers(0, d.size))
                d[i:i + int(rng.uniform(10, 120) * fs)] = np.nan
        f = StationFeatures(fs, rule.features)
        f.push(t0 + err, d)
        if len(f):
            set_arrival(f, PACKET_S, LATENCY_S)
            f._avail[:len(f)] -= err                # when it reaches us does not depend on its clock
            out[c] = f
    return out


def outcome(rows, truth):
    """What the record says about one planted or real event."""
    L = [r for r in rows if r["action"] == "LEVEL1" and 0 <= r["now"] - truth["t"] <= FOUND_S and abs(r["t0"] - truth["t"]) <= 120]
    out = dict(found=bool(L), in_time=False, delay_s=None, error_km=None, r90_km=None, inside_r90=None, index=None, log_force=None, withdrawn=False, reason="")
    if L:
        p, d = L[0]["position"], L[0]["now"] - truth["t"]
        e = float(dist_km(p["lat"], p["lon"], truth["lat"], truth["lon"]))
        out.update(in_time=d <= IN_TIME_S, delay_s=round(d, 1), error_km=round(e, 1), r90_km=p["r90_km"], inside_r90=e <= p["r90_km"], index=p["index"],
                   log_force=p["log_force"], withdrawn=any(r["action"] == "CANCEL" and r["incident"] == L[0]["incident"] for r in rows))
    else:
        why = [r["reason"] for r in rows if r["action"] in ("WATCH", "DROP") and r["now"] >= truth["t"]]
        out["reason"] = why[-1] if why else "signal on too few stations"
    return out


def pair_outcome(rows, first, second):
    """Two collapses: how many alarms, and is there one alarm for each? One alarm is never counted twice."""
    t = sorted(r["t0"] for r in rows if r["action"] == "LEVEL1" and 0 <= r["now"] - first["t"] <= second["t"] - first["t"] + FOUND_S)
    near = [(abs(v - first["t"]) <= 120, abs(v - second["t"]) <= 120) for v in t]
    return dict(alarms=len(t), separate=any(p[0] and q[1] for i, p in enumerate(near) for q in near[i + 1:]))


def trial(net, rule, volume_mm3, seed, background=None, radius_km=None, noise_factor=1.0, dead=0, clock_s=0.0, gap_share=0.0, second=None, keep=False, sweep=False):
    """second: (kind, seconds later) with kind "slide" (same size, other valley) or "quake" (magnitude 4.5 nearby)."""
    rng = np.random.default_rng([seed, int(volume_mm3 * 10)])
    rule = rule_for(net, rule)
    b = background or simulated_background(net, rng, noise_factor=noise_factor)
    extra = []
    if second:
        kind, later = second
        z = net.zones[rng.integers(len(net.zones))]
        src = S.landslide(volume_mm3 * 1e6, rng) if kind == "slide" else S.earthquake(4.5, 10.0, rng)
        extra = [scenario.Event(b["t_event"] + later, src, z.lat + rng.normal(0, 0.3), z.lon + rng.normal(0, 0.3))]
    x, truth = plant(b, net, volume_mm3, rng, radius_km, extra)
    F = _features(x, b["fs"], b["t0"], rule, net, rng, dead, clock_s, gap_share)
    e = fast_run(net, rule, F, truth["t"] - 300, truth["t"] + 900)
    d = sorted(float(dist_km(truth["lat"], truth["lon"], s.lat, s.lon)) for s in net.stations if s.code in F)
    r = dict(seed=seed, volume_mm3=volume_mm3, true_log_force=round(truth["log_force"], 2), third_station_km=round(d[2], 1) if len(d) > 2 else None, stations=len(d),
             **outcome(e.recorder.rows, truth))
    if second and second[0] == "slide":
        r.update(pair_outcome(e.recorder.rows, truth, dict(t=b["t0"] + extra[0].t)))
    if sweep:
        rows = judgements(net, rule, F, truth["t"] - 300, truth["t"] + FOUND_S + 2)
        r["sweep"] = {k: any(0 <= now - truth["t"] <= FOUND_S and abs(p.t0 - truth["t"]) <= 120 for now, p in alarms_from(rows, q)) for k, q in limits(rule)}
    if keep:
        r.update(features=F, rows=e.recorder.rows, t0=b["t0"], truth=truth)
    return r


# ---- background without a collapse -----------------------------------------------------------------------------------
# events per day. ASSUMED: about one magnitude 4 a month within 300 km, b-value 1; magnitude 5.5 and larger worldwide 1.4 a day
LOCAL_M15_PER_DAY, TELESEISM_PER_DAY, TELE_DEG = 10.0, 1.4, (25, 45, 70, 95)


def quiet_day(net, seed, n_s=86400):
    """One simulated day with earthquakes near and far, glitches, traffic and weather, but no collapse."""
    rng = np.random.default_rng([seed, 99])
    ev = []
    for _ in range(rng.poisson(LOCAL_M15_PER_DAY * n_s / 86400)):
        m = min(6.5, 1.5 + rng.exponential(1 / np.log(10)))
        r, a = 300 * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
        ev.append(scenario.Event(rng.uniform(0, n_s), S.earthquake(m, float(rng.choice([10, 30])), rng), net.centre[0] + r * np.cos(a) / 111.19,
                                 net.centre[1] + r * np.sin(a) / 98.0))
    for _ in range(rng.poisson(TELESEISM_PER_DAY * n_s / 86400)):
        ev.append(scenario.Event(rng.uniform(0, n_s), S.teleseism(min(8.0, 5.5 + rng.exponential(1 / np.log(10))), int(rng.choice(TELE_DEG)), rng)))
    return scenario.traces(net, n_s, FS, ev, rng, levels=draw_levels(net, rng))


class _Notebook(_FastEngine):
    """Writes down every judgement and never raises an alarm."""

    def judge(self, p, now):
        self.notes.append((now, p))
        return ["recording only"]


def judgements(net, rule, features, t0, t1):
    from types import SimpleNamespace
    import valleyalarm.replay as R
    keep, R._FastEngine = R._FastEngine, _Notebook
    _Notebook.notes = notes = []
    try:
        fast_run(net, rule_for(net, rule), features, t0, t1)
    finally:
        R._FastEngine = keep
    slim = ("inliers", "n_lp_in", "n_hf_in", "p_region", "r90_km", "log_force", "d_index", "t0", "lat", "lon")
    return [(now, SimpleNamespace(**{k: getattr(p, k) for k in slim})) for now, p in notes]


def limits(rule):
    """The rule with one limit changed at a time."""
    return [(("index", v), rule.with_(decide=dict(max_d=v))) for v in SWEEP_INDEX] + [(("force", v), rule.with_(decide=dict(min_log_force=v))) for v in SWEEP_FORCE]


def alarms_from(rows, rule, dead_s=400.0):
    """(time, position) of each level 1 these judgements would have raised under another rule. Same conditions as the engine."""
    judge = _FastEngine.judge.__get__(type("R", (), dict(rule=rule))())
    out, since, last, free = [], None, None, -np.inf
    for now, p in rows:
        if last is not None and now - last > 1.5 * rule.decide.tick_s:
            since = None
        last = now
        if judge(p, now):
            since = None
            continue
        since = now if since is None else since
        if now - since >= rule.decide.confirm_s and now > free:
            out.append((now, p))
            free = now + dead_s
    return out


# ---- the valley: true flow speed differs from the table ---------------------------------------------------------------
def valley_cases(net, rule, n, volume_mm3=100.0):
    """n collapses that were found, kept with their features, so that many flows can be tried on each."""
    out, seed = [], 700
    while len(out) < n:
        r = trial(net, rule, volume_mm3, seed, keep=True)
        if r["found"]:
            out.append(r)
        seed += 1
    return out


def valley_trial(net, rule, case, speed_factor, seed, hours=3.0, only=None):
    """speed_factor: true travel time / table travel time. only: kinds of valley site that exist."""
    rng, places = np.random.default_rng([seed, 7]), load_places()
    t0, truth = case["t0"], case["truth"]
    zone = min(net.zones, key=lambda z: dist_km(z.lat, z.lon, truth["lat"], truth["lon"])).code
    ev = scenario.Event(truth["t"] - t0, S.landslide(case["volume_mm3"] * 1e6, rng), truth["lat"], truth["lon"], zone=zone, speed_factor=speed_factor)
    vx, arrive = scenario.valley(net, places, int(truth["t"] - t0 + hours * 3600), [ev], rng)
    kind = {v.code: v.kind for v in net.valley_sensors}
    rows = [ValleyRow(c, t0 + i, float(x[i]), t0 + i + LATENCY_S) for c, x in vx.items() if only is None or kind[c] in only for i in np.flatnonzero(np.isfinite(x))]
    rows.sort(key=lambda q: (q.t_avail, q.code))
    e = fast_run(net, rule, case["features"], truth["t"] - 300, truth["t"] + hours * 3600, valley=rows)
    L1 = [r for r in e.recorder.rows if r["action"] == "LEVEL1"]
    L2 = [r for r in e.recorder.rows if r["action"] == "LEVEL2"]
    mid = {p.name: truth["t"] + 60 * speed_factor * 0.5 * (p.lo_min + p.hi_min) for p in places if p.zone == zone}

    def share(r, after):
        z = [q for q in r["zones"] if q["code"] == zone]
        w = [a["from"] <= mid[a["place"]] <= a["to"] for a in (z[0]["arrivals"] if z else []) if mid[a["place"]] > after]
        return (sum(w), len(w)) if z else (0, sum(v > after for v in mid.values()))

    r = dict(speed_factor=speed_factor, seed=seed, zone=zone, level2=bool(L2), key=L2[0]["valley"]["key"] if L2 else "", window1=None, window2=None, wait_s=None, true_signal=None)
    if L1:
        k, n = share(L1[0], truth["t"])
        r["window1"] = k / n if n else None
    if L2:
        s = L2[0]["valley"]["sensor"]
        ta = t0 + arrive[s][0] if arrive[s] else np.nan
        r["wait_s"] = round(L2[0]["now"] - ta, 1)
        r["true_signal"] = bool(-30 <= L2[0]["now"] - ta <= 600)
        k, n = share(L2[0], L2[0]["now"])
        r["window2"] = k / n if n else None
    return r


# ---- second key by chance ----------------------------------------------------------------------------------------------
def silence_by_chance(net, rule, zone, outages_per_site_day, n, seed, mean_outage_s=3600.0, shaking=None):
    """A FALSE level 1 and no flow: how often does a site fall silent at a time that fits?

    outages_per_site_day and mean_outage_s are ASSUMED. shaking = (share, mean delay in s): an earthquake cuts each
    site with probability `share`, after a delay (battery runs down, mast fails) drawn from an exponential.
    """
    rng, places = np.random.default_rng([seed, int(outages_per_site_day * 1000)]), load_places()
    beat = [v for v in net.valley_sensors if v.kind == "heartbeat"]
    proto = {v.code: Site(v, rule, places) for v in beat}
    t0 = 7200.0
    end = max(proto[v.code].window(t0)[1] for v in beat if v.zone == zone) + 600
    lam = outages_per_site_day / 86400
    quiet = {v.code: proto[v.code].quiet_after for v in beat}
    agree = 0
    for _ in range(n):
        reports, checks = {}, []
        for v in beat:
            t = np.arange(rng.uniform(0, v.interval_s), end + 1, v.interval_s)
            cuts = [(u, u + rng.exponential(mean_outage_s)) for u in np.sort(rng.uniform(0, end, rng.poisson(lam * end)))]
            if shaking and rng.random() < shaking[0]:
                cuts.append((t0 + rng.exponential(shaking[1]), np.inf))
            for a, b in cuts:
                t = t[(t < a) | (t > b)]
                checks.append(a + quiet[v.code] + v.interval_s + 10)
            reports[v.code] = t + v.latency_s
        for now in sorted(c for c in checks if t0 + 30 < c < end + 600):
            sites = []
            for v in beat:
                q = Site.__new__(Site)
                q.__dict__.update(proto[v.code].__dict__)
                q._av = reports[v.code][reports[v.code] <= now].tolist()
                sites.append(q)
            if silence_key(sites, [zone], t0, now)[0]:
                agree += 1
                break
    exposed = sum(np.subtract(*reversed(proto[v.code].window(t0))) + v.interval_s for v in beat if v.zone == zone)
    p_long = float(np.mean([np.exp(-quiet[v.code] / mean_outage_s) for v in beat]))
    return dict(outages_per_site_day=outages_per_site_day, trials=n, agree=agree, formula=float(1 - np.exp(-lam * exposed * p_long)), exposed_site_min=exposed / 60)


def table_time_s(net, code):
    v = next(q for q in net.valley_sensors if q.code == code)
    return 60 * table_minutes(v.zone, v.km, load_places())


REASONS = OrderedDict([("signal on too few stations", "too few stations"), ("stations agree", "too few stations"), ("long-period push on", "push on too few stations"),
                       ("no long-period", "push on too few stations"), ("short-period shaking on", "no shaking seen"), ("no short", "no shaking seen"),
                       ("outside", "placed outside the region"), ("too uncertain", "position too uncertain"), ("too much short", "looked like an earthquake"),
                       ("push too weak", "too weak"), ("slowly", "grew too slowly")])


def short_reason(text):
    return next((v for k, v in REASONS.items() if k in text), text[:40])
