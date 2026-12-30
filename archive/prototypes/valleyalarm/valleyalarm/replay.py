"""Run an archive as if it were arriving now.

`replay` hands over packets in the order in which they would have reached us and never opens a later packet
before its time. `fast_run` gives the same decisions for months of data by skipping quiet stretches; that the
two agree is tested. Reading files needs ObsPy.
"""
from __future__ import annotations

import heapq
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .engine import Engine, Packet
from .features import StationFeatures

DAY = 86400


def _files(root, code, day):
    """SDS tree (YEAR/NET/STA/CHAN.D/NET.STA.LOC.CHAN.D.YEAR.DAY) or a flat folder / single file."""
    root = Path(root)
    if root.is_file():
        return [root]
    n, s, loc, c = code.split(".")
    d = datetime.fromtimestamp(day, timezone.utc)
    p = root / str(d.year) / n / s / f"{c}.D" / f"{code}.D.{d.year}.{d.timetuple().tm_yday:03d}"
    if p.exists():
        return [p]
    return sorted(root.glob("*.mseed"))


def read_day(root, station, day):
    """Unbroken pieces of one station-day: list of (start time, sampling rate, velocity in m/s)."""
    import obspy
    out, n = [], station.code.split(".")
    for f in _files(root, station.code, day):
        if f.stat().st_size == 0:
            continue
        st = obspy.read(str(f))
        for t in st.select(network=n[0], station=n[1], location=n[2], channel=n[3]):
            t = t.slice(obspy.UTCDateTime(day), obspy.UTCDateTime(day + DAY) - t.stats.delta / 2)
            if len(t.data):
                out.append((t.stats.starttime.timestamp, t.stats.sampling_rate, t.data / station.scale))
    return sorted(out, key=lambda q: q[0])


def _station_packets(root, station, t0, t1, packet_s, latency_s):
    day = np.floor(t0 / DAY) * DAY
    newest = -np.inf
    while day < t1:
        for start, fs, x in read_day(root, station, day):
            i = max(0, int(np.ceil((t0 - start) * fs - 1e-6)))
            while i < len(x):
                t = start + i / fs
                if t >= t1:
                    break
                # packets end on whole multiples of packet_s, like records of fixed length
                edge = (np.floor(t / packet_s + 1e-9) + 1) * packet_s
                j = min(len(x), max(i + 1, int(np.ceil((edge - start) * fs - 1e-6))))
                newest = max(newest, max(edge, start + j / fs) + latency_s)
                yield Packet(station.code, t, fs, x[i:j], newest)
                i = j
        day += DAY


def archive_packets(root, network, t0, t1, packet_s=5.0, latency_s=None):
    """All stations merged by time of arrival."""
    its = [_station_packets(root, s, t0, t1, packet_s, s.latency_s if latency_s is None else latency_s) for s in network.stations]
    return heapq.merge(*its, key=lambda p: (p.t_avail, p.code))


def read_valley_file(path):
    """JSON lines {"received": epoch seconds, "msg": {format v1}} sorted by receive time."""
    rows = [json.loads(q) for q in Path(path).read_text(encoding="utf-8").splitlines() if q.strip()]
    return sorted(((float(r["received"]), json.dumps(r["msg"], separators=(",", ":")).encode()) for r in rows), key=lambda q: q[0])


def replay(root, network, rule, t0, t1, packet_s=5.0, latency_s=None, out_dir=None, valley=(), simulated=False):
    """Packet by packet, exactly as live. Stops at clock time t1."""
    e = Engine(network, rule, simulated=simulated, out_dir=out_dir)
    msgs = sorted(valley, key=lambda q: q[0])
    k = 0
    for p in archive_packets(root, network, t0, t1, packet_s, latency_s):
        while k < len(msgs) and msgs[k][0] <= min(p.t_avail, t1):
            e.feed_message(msgs[k][1], msgs[k][0])
            k += 1
        if p.t_avail > t1:
            break
        e.feed(p)
    for t, m in msgs[k:]:
        if t <= t1:
            e.feed_message(m, t)
    e.advance(t1)
    return e


# ---- fast path -----------------------------------------------------------------------------------------------------
def set_arrival(f: StationFeatures, packet_s, latency_s):
    """Arrival time of each row if data had come in packets that end on multiples of packet_s."""
    f._avail[:len(f)] = np.ceil(f.times / packet_s - 1e-9) * packet_s + latency_s


def features_from_arrays(x, fs, t0, rule, packet_s=5.0, latency_s=5.0):
    out = {}
    for code, d in x.items():
        f = StationFeatures(fs, rule.features)
        f.push(t0, d)
        set_arrival(f, packet_s, latency_s)
        out[code] = f
    return out


def features_from_archive(root, network, rule, t0, t1, packet_s=5.0, latency_s=None):
    out = {}
    for s in network.stations:
        f, day = None, np.floor(t0 / DAY) * DAY
        while day < t1:
            for start, fs, x in read_day(root, s, day):
                i, j = max(0, int(np.ceil((t0 - start) * fs - 1e-6))), max(0, int(np.ceil((t1 - start) * fs - 1e-6)))
                if f is None:
                    f = StationFeatures(fs, rule.features)
                f.push(start + i / fs, x[i:j])
            day += DAY
        if f is not None and len(f):
            set_arrival(f, packet_s, s.latency_s if latency_s is None else latency_s)
            out[s.code] = f
    return out


def _busy(engine, t0, t1):
    """Stretches of time in which enough stations have something to say."""
    P, D = engine.rule.pick, engine.rule.decide
    lim, ev = P.window_s + 60, []
    for f in engine.feat.values():
        with np.errstate(invalid="ignore"):
            hot = f.col("ok") & ((f.col("lp_env") >= P.lp_on * f.col("lp_noise")) | (f.col("hf_env") >= P.hf_on * f.col("hf_noise")))
        a = f.avail[hot]
        if a.size:
            cut = np.flatnonzero(np.diff(a) > lim)
            ev += [(t, 1) for t in np.r_[a[0], a[cut + 1]]] + [(t + lim, -1) for t in np.r_[a[cut], a[-1]]]
    ev.sort(key=lambda q: (q[0], -q[1]))
    out, n, start = [], 0, None
    for t, s in ev:
        n += s
        if n >= D.min_stations and start is None:
            start = t
        elif n < D.min_stations and start is not None:
            out.append((start, t))
            start = None
    return [(max(a, t0), min(b, t1)) for a, b in out if b > t0 and a < t1]


class _FastEngine(Engine):
    _now_busy = False

    def _evaluate(self, now):
        self._hot = {k: now for k in range(self.rule.decide.min_stations)} if self._now_busy else {}
        super()._evaluate(now)

    def _check_health(self, now):
        pass


def fast_run(network, rule, features, t0, t1, simulated=True, out_dir=None, valley=(), every_tick=False):
    """Same decisions as packet by packet, without the HEALTH lines. valley: rows in order of arrival."""
    e = _FastEngine(network, rule, simulated=simulated, out_dir=out_dir, features=features)
    dt, iv, k, v = rule.decide.tick_s, _busy(e, t0, t1), 0, 0
    now = np.floor(t0 / dt) * dt + dt
    valley = list(valley)
    while now < t1:
        while k < len(iv) and iv[k][1] < now:
            k += 1
        e._now_busy = k < len(iv) and iv[k][0] <= now
        while v < len(valley) and valley[v].t_avail <= now:
            q = valley[v]
            e.sites[q.code].row(q.t, q.value, q.t_avail)
            v += 1
        live = [i for i in e.incidents if i.open]
        if e._now_busy or e._watch or live or every_tick:
            e._evaluate(now)
            e._tick = now
            if live and not e._now_busy and not e.sites and not e._watch and all(now - i.opened > rule.decide.review_s for i in live):
                stop = min([i.expires for i in live if i.open] + [iv[k][0] if k < len(iv) else t1])    # nothing can happen before
                now = max(now + dt, np.ceil(stop / dt) * dt)
                continue
            now += dt
        else:
            now = np.ceil(iv[k][0] / dt) * dt if k < len(iv) else t1
    return e
