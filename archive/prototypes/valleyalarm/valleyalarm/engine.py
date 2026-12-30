"""From packets to decisions.

The engine only ever knows what has arrived. Every `tick_s` seconds of clock time it looks at the rows that have
reached it, never at later ones, so the same code runs on simulated data, on an archive, and on a live feed.

Levels
  1  collapse detected, check      several stations, long-period push present, too little short-period shaking
                                   for an earthquake of that size, position inside the watched region
  2  flow confirmed                level 1 plus a valley key (see valley.py), or two valley sensors in order
Every decision, including the ones not to alarm, is written to the record with its reasons.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from . import cap
from .arrivals import arrivals
from .features import StationFeatures
from .geo import dist_km
from .locate import Grid, Obs, locate
from .messages import utc
from .record import Recorder
from .sensor_message import BadMessage, Reader
from .valley import Site, order_key, silence_key


@dataclass(frozen=True)
class Packet:
    code: str            # NET.STA.LOC.CHA
    t0: float            # time of the first sample, from the station clock
    fs: float
    data: np.ndarray     # m/s
    t_avail: float       # when it reached us, from our clock


@dataclass(frozen=True)
class ValleyRow:
    code: str
    t: float
    value: float
    t_avail: float


@dataclass
class Incident:
    id: str
    level: int
    t0: float
    lat: float
    lon: float
    r90_km: float
    log_force: float
    d_index: float
    stations: tuple
    zones: list
    opened: float
    expires: float = 0.0
    factor: float | None = None
    key: dict | None = None
    last_update: float = 0.0
    n_obs: int = 0
    doubt_since: float | None = None
    starts: dict = field(default_factory=dict)      # first start time stated by each station, kept for good
    open: bool = True
    refs: list = field(default_factory=list)
    n_cap: int = 0


class Engine:
    def __init__(self, network, rule, simulated=True, out_dir=None, keys=None, features=None):
        if rule.decide.min_stations < 2:
            raise ValueError("min_stations must be at least 2: no single station may raise an alarm")
        self.net, self.rule, self.simulated = network, rule, simulated
        self.out = Path(out_dir) if out_dir else None
        self.recorder = Recorder(self.out / "decisions.jsonl" if self.out else None)
        self.sta = {s.code: s for s in network.stations}
        self.feat = dict(features or {})
        self.grid = Grid(network.centre, network.region_km)
        self.sites = {v.code: Site(v, rule, network.places) for v in network.valley_sensors}
        self.zone = {z.code: z for z in network.zones}
        self.reader = Reader(keys or {})
        self.incidents: list[Incident] = []
        self._tick = None
        self._good_since = None
        self._watch = None
        self._health = {}
        self._clock_bad = {}
        self._hot = {}
        self._valley_done = {}
        self._n = 0
        self.recorder.write(dict(now=0, action="START", rule=rule.sha256, rule_name=rule.raw["name"], network=network.name,
                                 stations_real=network.real, simulated=simulated, note="RESEARCH TEST. Not a life-safety system."))

    # ---- input -------------------------------------------------------------------------------------------------
    def feed(self, item):
        """Give one packet or valley row, in order of arrival."""
        self.advance(item.t_avail)
        if isinstance(item, ValleyRow):
            self.sites[item.code].row(item.t, item.value, item.t_avail)
            return
        if item.code not in self.sta:
            return
        end = item.t0 + (len(item.data) - 1) / item.fs
        if end > item.t_avail + 2.0:            # data from the future: that clock cannot be trusted
            if not self._clock_bad.get(item.code):
                self._log(item.t_avail, "HEALTH", reason=f"{item.code}: clock is {end - item.t_avail:.0f} s or more ahead, station shut out")
            self._clock_bad[item.code] = True
            return
        self._clock_bad[item.code] = False
        f = self.feat.get(item.code)
        if f is None:
            f = self.feat[item.code] = StationFeatures(item.fs, self.rule.features)
        n = len(f)
        f.push(item.t0, item.data, item.t_avail)
        if len(f) > n:
            P = self.rule.pick
            hot = f.col("ok")[n:] & ((f.col("lp_env")[n:] >= P.lp_on * f.col("lp_noise")[n:]) | (f.col("hf_env")[n:] >= P.hf_on * f.col("hf_noise")[n:]))
            if hot.any():
                self._hot[item.code] = item.t_avail

    def feed_message(self, raw: bytes, now: float):
        """One valley sensor message in format v1. Bad messages are refused and recorded, never fatal."""
        self.advance(now)
        try:
            m = self.reader.read(raw, now)
            if m["site"] not in self.sites:
                raise BadMessage(f"unknown site {m['site']}")
        except BadMessage as e:
            self._log(now, "REFUSED", reason=f"valley message: {e}")
            return
        self.sites[m["site"]].message(m, now)
        self._valley(now)

    def advance(self, now: float):
        """Run every tick that lies before `now`."""
        dt = self.rule.decide.tick_s
        if self._tick is None:
            self._tick = np.floor(now / dt) * dt
            return
        while self._tick + dt < now:
            self._tick += dt
            self._evaluate(self._tick)

    # ---- one tick ------------------------------------------------------------------------------------------------
    def _evaluate(self, now):
        if now % 30 < self.rule.decide.tick_s:
            self._check_health(now)
        lim = self.rule.pick.window_s + 60
        hot = sum(1 for t in self._hot.values() if now - t <= lim)
        if hot >= self.rule.decide.min_stations or self._watch or any(i.open and now - i.opened <= self.rule.decide.review_s for i in self.incidents):
            self._seismic(now)
        if self.sites and (now % 10 < self.rule.decide.tick_s):
            self._valley(now)
        self._expire(now)

    def _view(self, code, now, n):
        """The last n rows of a station that had arrived by `now`."""
        f = self.feat[code]
        e = int(np.searchsorted(f.avail, now, "right"))
        a = max(0, e - n)
        return f, a, e

    def picks(self, now):
        """What each station says right now: at most one long-period and one short-period signal each."""
        P, obs, silent, healthy = self.rule.pick, [], [], 0
        for code in self.feat:
            f, a, e = self._view(code, now, P.lookback_s)
            if e == 0 or now - (f.t0 + e - 1) > 60 or self._clock_bad.get(code):
                continue
            ok = f.col("ok")[a:e]
            if not ok[-1]:
                continue
            healthy += 1
            s = self.sta[code]
            lp, hf = (tuple(f.col(k + c)[a:e] for c in ("_env", "_noise")) for k in ("lp", "hf"))
            r = _pick(*lp, ok, P.lp_on, P.lp_off, P.lp_rise, e - a - P.window_s)
            if r is None:
                silent.append((code, s.lat, s.lon, float(lp[1][-1])))
                q = _pick(*hf, ok, P.hf_on, P.hf_off, P.hf_rise, e - a - P.window_s)
            else:
                # what matters is the shaking that goes with the push, not a stronger one minutes earlier
                obs.append(Obs(code, s.lat, s.lon, "lp", float(f.t0 + a + r[0]), float(np.log10(r[1]))))
                q = _pick(*hf, ok, P.hf_on, P.hf_off, P.hf_rise, r[0] - P.hf_before_s, r[0] + P.hf_after_s, keep_untimed=True)
            if q is not None:
                obs.append(Obs(code, s.lat, s.lon, "hf", float(f.t0 + a + q[0]), float(np.log10(q[1]))))
        return obs, silent, healthy

    def judge(self, p, now):
        """Reasons not to alarm. Empty list = collapse."""
        D, why = self.rule.decide, []
        if len(p.inliers) < D.min_stations:
            why.append(f"only {len(p.inliers)} stations agree on time, {D.min_stations} needed")
        if p.n_lp_in < D.min_lp_stations:
            why.append(f"long-period push on {p.n_lp_in} stations, {D.min_lp_stations} needed" if p.n_lp_in else "no long-period push")
        if p.n_hf_in < D.min_hf_stations:
            why.append(f"short-period shaking on {p.n_hf_in} stations, {D.min_hf_stations} needed: looks like a distant earthquake")
        if p.p_region < D.min_p_region:
            why.append(f"probably outside the watched region (inside: {p.p_region:.0%})")
        if p.r90_km > D.max_r90_km:
            why.append(f"position too uncertain ({p.r90_km:.0f} km)")
        if now - p.t0 > D.max_age_s:
            why.append(f"grew too slowly ({now - p.t0:.0f} s): looks like passing waves")
        if np.isfinite(p.d_index) and p.d_index > D.max_d:
            why.append(f"too much short-period shaking for a collapse (index {p.d_index:+.1f}): looks like an earthquake")
        if np.isfinite(p.d_index) and p.d_index < D.min_d:
            why.append(f"far too little short-period shaking (index {p.d_index:+.1f}): looks like a distant earthquake")
        if not p.log_force >= D.min_log_force:
            why.append("push too weak")
        if p.log_force > D.max_log_force:       # Mount St Helens 1980: about 1e13 N, Kanamori & Given 1982
            why.append("push stronger than the largest landslide on record: looks like an earthquake")
        return why

    def _seismic(self, now):
        D = self.rule.decide
        obs, silent, _ = self.picks(now)
        for inc in self.incidents:
            if inc.open and inc.stations and now - inc.opened <= D.review_s and now % 10 < D.tick_s:
                self._review(inc, obs, silent, now)
        known = [o for i in self.incidents if i.stations for o in self._belongs(obs, i)]
        free = [o for o in obs if o not in known]
        n = {k: sum(o.kind == k for o in free) for k in ("lp", "hf")}
        if len({o.sta for o in free}) < D.min_stations or n["lp"] < D.min_lp_stations or n["hf"] < D.min_hf_stations:
            self._good_since = None
            if self._watch:
                self._log(now, "DROP", reason=self._watch["why"], seconds=round(now - self._watch["since"]))
                self._watch = None
            return
        p = locate(free, self.grid, self.rule, silent, now)
        why = self.judge(p, now)
        if self._watch is None:
            self._watch = dict(since=now, why="; ".join(why))
            self._log(now, "WATCH", reason="; ".join(why) or "looks like a collapse", stations=sorted({o.sta for o in free}), position=_pos(p))
        self._watch["why"] = "; ".join(why) or "signal faded before it was confirmed"
        if why:
            self._good_since = None
            return
        if self._good_since is None:
            self._good_since = now
        if now - self._good_since >= D.confirm_s:
            self._open(p, free, now)

    def _belongs(self, obs, inc):
        """Signals that fit this collapse in time. Shaking without a start time goes with the push of its station."""
        until = {o.sta: inc.t0 + float(dist_km(inc.lat, inc.lon, o.lat, o.lon)) / 2.5 + self.rule.decide.merge_s for o in obs}
        yes = {(o.sta, o.kind) for o in obs if inc.t0 - 90 <= o.t <= until[o.sta]}
        return [o for o in obs if (o.sta, o.kind) in yes or (np.isnan(o.t) and (o.sta, "lp") in yes)]

    # ---- incidents -------------------------------------------------------------------------------------------------
    def _open(self, p, obs, now):
        self._good_since, self._watch = None, None
        i = Incident(self._new_id(p.t0), 1, p.t0, p.lat, p.lon, p.r90_km, p.log_force, p.d_index, tuple(sorted(p.inliers)),
                     self._zones_near(p), now, last_update=now, n_obs=len(obs))
        i.starts = {(o.sta, o.kind): o.t for o in obs}
        i.expires = self._level1_end(i)
        self.incidents.append(i)
        self._say(i, "level1", "LEVEL1", now, "long-period push on several stations with little short-period shaking", position=_pos(p))

    def _review(self, inc, obs, silent, now):
        """Later data may move the position, change the size, or show that it was an earthquake after all."""
        D = self.rule.decide
        # a later, larger pulse must not move the start times: that once withdrew a true alarm (Bingham Canyon 2013)
        mine = [replace(o, t=inc.starts.setdefault((o.sta, o.kind), o.t)) for o in self._belongs(obs, inc)]
        if len(mine) < max(2, inc.n_obs):
            return
        p = locate(mine, self.grid, self.rule, silent, now)
        if p.d_index > D.cancel_d:
            inc.doubt_since = inc.doubt_since or now
            if now - inc.doubt_since >= D.cancel_confirm_s and inc.level == 1:
                self._close(inc, "cancel", "CANCEL", now, "later data point to an earthquake")
            return
        if p.p_region < 0.2:        # a worse fit is no reason to withdraw: on test data this only ever hit true alarms
            return
        inc.doubt_since = None
        old = (inc.zones and [z["code"] for z in inc.zones], self.size(inc.log_force)[0])
        zones = self._zones_near(p)
        new = (zones and [z["code"] for z in zones], self.size(p.log_force)[0])
        inc.n_obs = len(mine)
        if new != old and now - inc.last_update >= 30:
            inc.t0, inc.lat, inc.lon, inc.r90_km = p.t0, p.lat, p.lon, p.r90_km
            inc.log_force, inc.d_index, inc.stations = p.log_force, p.d_index, tuple(sorted(p.inliers)) or inc.stations
            if inc.level == 1:
                inc.zones = zones
                inc.expires = self._level1_end(inc)
            inc.last_update = now
            self._say(inc, "update", "UPDATE", now, "position or size changed", position=_pos(p))

    def size(self, log_force):
        """Class S, M, L, XL and a volume range in million m3 (mass = 0.54 x peak force, Ekstrom & Stark 2013)."""
        S = self.rule.size
        v = S.mass_per_force * 10 ** log_force / S.density / 1e6
        return "SMLX"[int(np.searchsorted(S.classes_mm3, v))].replace("X", "XL"), (v / S.factor, v * S.factor)

    def _zones_near(self, p):
        """Valleys that could be the source, most likely first. All of them are told, because the position is rough."""
        out = []
        for z in self.net.zones:
            d = float(dist_km(p.lat, p.lon, z.lat, z.lon))
            near = dist_km(self.grid.lat, self.grid.lon, z.lat, z.lon) <= 15
            share = float(p.p[near].sum())
            if d <= p.r90_km + 15 or share >= 0.05:
                out.append((share, z))
        tot = sum(s for s, _ in out) or 1.0
        return [dict(code=z.code, name=z.name, share=round(s / tot, 2)) for s, z in sorted(out, key=lambda q: -q[0])]

    def _level1_end(self, inc):
        """Level 1 lasts until the flow should have passed the last valley sensor, or its last table place."""
        w = [s.window(inc.t0)[1] for z in inc.zones for s in self.sites.values() if s.s.zone == z["code"] and s.s.kind != "heartbeat"]
        if w:
            return max(w) + 120
        hi = [p.hi_min * 60 for z in inc.zones for p in self.net.places if p.zone == z["code"]]
        return inc.t0 + (min(max(hi), 7200) if hi else 3600)

    def _valley(self, now):
        sites = list(self.sites.values())
        for inc in self.incidents:
            if not inc.open:
                continue
            measured = inc.key and inc.key["key"] == "measured"
            if not measured:
                hit = []
                for s in sites:
                    if s.s.kind == "heartbeat":
                        continue
                    a, b = s.window(inc.t0)
                    t = s.flow_between(a, min(b, now))
                    if t is not None:
                        hit.append((t, s))
                if hit:
                    t, s = min(hit, key=lambda q: q[0])
                    self._confirm(inc, s, t, now)
                    continue
            if inc.level == 1:
                s, why = silence_key(sites, [z["code"] for z in inc.zones], inc.t0, now)
                if s:
                    self._confirm_by_silence(inc, s, now)
                elif why and not inc.__dict__.get("_told"):
                    inc.__dict__["_told"] = True
                    self._log(now, "NOTE", incident=inc.id, reason="silence not counted: " + why)
            elif inc.key and inc.key["key"] == "silence" and not self.sites[inc.key["sensor"]].silent(now):
                inc.level, inc.key = 1, None
                inc.expires = max(self._level1_end(inc), now + 60)
                self._say(inc, "update", "LOWER", now, "the silent site is reporting again, back to level 1")
        k = order_key([s for s in sites if not self._explained(s, now)], now, self.rule.valley.order_speed_ms)
        if k:
            self._open_from_valley(k, now)

    def _explained(self, s, now):
        t = s.new_flow(now)
        if t is None:
            return False
        if any(i.level == 2 and i.zones and s.s.zone == i.zones[0]["code"] and i.t0 <= t <= i.expires + 3600 for i in self.incidents):
            return True
        return any(i.stations and i.t0 <= t < s.window(i.t0)[0] for i in self.incidents)       # shaking of a known collapse

    def _confirm(self, inc, s, t, now):
        z = self.zone[s.s.zone]
        elapsed = t - inc.t0
        inc.factor = elapsed / s.table_s
        moved = not inc.zones or inc.zones[0]["code"] != z.code
        inc.zones = [dict(code=z.code, name=z.name, share=1.0)]
        was, inc.level = inc.level, 2
        inc.key = dict(key="measured", sensor=s.s.code, sensors=[s.s.code], zone_name=z.name, onset=t, factor=round(inc.factor, 2),
                       text=f"Sensor {s.s.code}, {s.s.km:.0f} km down the valley, measured a sustained signal from {utc(t)} (UTC), "
                            f"{elapsed / 60:.1f} min after the collapse.")
        inc.expires = self._level2_end(inc)
        why = "valley sensor above its limit at a time the flow could be there" + ("; valley corrected by the sensor" if moved else "")
        self._say(inc, "level2" if was == 1 else "update", "LEVEL2" if was == 1 else "UPDATE", now, why)

    def _confirm_by_silence(self, inc, s, now):
        z = self.zone[s.s.zone]
        inc.level = 2
        inc.key = dict(key="silence", sensor=s.s.code, sensors=[s.s.code], zone_name=z.name, onset=s.last_report(),
                       text=f"Site {s.s.code}, {s.s.km:.0f} km down the valley, stopped reporting after {utc(s.last_report())} (UTC), "
                            "when a flow could have reached it. No sensor has measured the flow; a power or radio fault is possible.")
        inc.expires = self._level2_end(inc)
        self._say(inc, "level2", "LEVEL2", now, "a site that reported regularly fell silent when the flow could have reached it")

    def _open_from_valley(self, k, now):
        a, ta, b, tb, v = k
        z = self.zone[a.s.zone]
        t0 = ta - (tb - ta) * a.table_s / max(b.table_s - a.table_s, 1.0)
        i = Incident(self._new_id(t0), 2, t0, z.lat, z.lon, 25.0, np.nan, np.nan, (), [dict(code=z.code, name=z.name, share=1.0)], now)
        i.factor = (tb - t0) / b.table_s
        i.key = dict(key="measured", sensor=b.s.code, sensors=[a.s.code, b.s.code], zone_name=z.name, onset=ta, factor=round(i.factor, 2),
                     text=f"Sensors {a.s.code} and {b.s.code} rose one after the other, {v:.0f} m/s apart. No collapse was detected by the seismic stations.")
        i.expires = self._level2_end(i)
        self.incidents.append(i)
        self._say(i, "level2", "LEVEL2", now, "two valley sensors in downstream order")

    def _level2_end(self, inc):
        a = self._arrivals(inc, inc.zones[0]["code"])
        return max([x["to"] for x in a] or [inc.t0 + 7200]) + self.rule.valley.tail_min * 60

    def _arrivals(self, inc, zone):
        if inc.factor:
            return arrivals(zone, inc.t0, self.net.places, inc.factor, self.rule.valley.eta_spread)
        return arrivals(zone, inc.t0, self.net.places)

    def _expire(self, now):
        for inc in self.incidents:
            if inc.open and now >= inc.expires:
                if inc.level == 2:
                    why = "the last arrival window has passed"
                else:
                    zones = [z["code"] for z in inc.zones]
                    alive = [s.s.code for s in self.sites.values() if s.s.zone in zones and s.s.kind != "heartbeat" and s._av and not s.silent(now)]
                    why = f"no flow seen by {', '.join(alive)}" if alive else "time ran out with no working valley sensor, so nothing is known about a flow"
                self._close(inc, "expire", "EXPIRE", now, why)

    def cancel(self, incident, who, reason, now):
        """A named person withdraws a message."""
        for i in self.incidents:
            if i.id == incident and i.open:
                self._close(i, "cancel", "CANCEL", now, reason, who=who)
                return
        raise KeyError(f"no open incident {incident}")

    def _close(self, inc, kind, action, now, reason, **kw):
        inc.open = False
        self._say(inc, kind, action, now, reason, **kw)

    def _new_id(self, t0):
        self._n += 1
        return "VA-" + utc(t0).replace("-", "").replace(":", "").replace(" ", "T") + f"Z-{self._n}"

    # ---- output --------------------------------------------------------------------------------------------------------
    def info(self, inc, now):
        size, vol = self.size(inc.log_force) if np.isfinite(inc.log_force) else ("unknown", (0.0, 0.0))
        return dict(incident=inc.id, level=inc.level, now=now, t0=inc.t0, lat=inc.lat, lon=inc.lon, r90_km=inc.r90_km, size_class=size, volume_mm3=vol,
                    zones=[dict(z, arrivals=self._arrivals(inc, z["code"])) for z in inc.zones], stations=list(inc.stations), valley=inc.key,
                    expires=inc.expires, rule=self.rule.sha256, simulated=self.simulated)

    def _say(self, inc, kind, action, now, reason, **kw):
        info, name = self.info(inc, now), None
        if self.out:
            inc.n_cap += 1
            name = cap.identifier(inc.id, inc.n_cap)
            cap.write(self.out / "cap", cap.build(kind, info, inc.n_cap, inc.refs, reason), name)
            inc.refs.append((name, now))
        keep = {k: info[k] for k in ("incident", "level", "size_class", "volume_mm3", "zones", "stations", "valley", "expires")}
        self._log(now, action, reason=reason, t0=inc.t0, delay_s=round(now - inc.t0, 1), cap_file=name, **{**keep, **kw})

    def _log(self, now, action, **kw):
        self.recorder.write(dict(now=now, time=utc(now), action=action, **kw))

    def _check_health(self, now):
        bad, good = [], 0
        for code in self.sta:
            state = "no data yet"
            if self._clock_bad.get(code):
                state = "clock wrong"
            elif code in self.feat and len(self.feat[code]):
                f, a, e = self._view(code, now, 1)
                state = "no data yet" if e == 0 else "late" if now - (f.t0 + e - 1) > 60 else "ok" if f.col("ok")[e - 1] else "settling or dead"
            good += state == "ok"
            bad += [f"{code} {state}"] if state != "ok" else []
        blind = good < self.rule.decide.min_stations
        key = (tuple(bad), blind)
        if key != self._health.get("key"):
            self._health["key"] = key
            self._log(now, "HEALTH", reason=("network is blind: " if blind else "") + f"{good} of {len(self.sta)} stations usable" + (": " + ", ".join(bad) if bad else ""), usable=good, blind=blind)


def _pos(p):
    r = lambda x, n: None if not np.isfinite(x) else round(float(x), n)
    return dict(lat=r(p.lat, 3), lon=r(p.lon, 3), t0=r(p.t0, 1), r90_km=r(p.r90_km, 1), p_region=r(p.p_region, 3), log_force=r(p.log_force, 2),
                ml_hf=r(p.ml_hf, 2), index=r(p.d_index, 2), n_lp=p.n_lp_in, n_hf=p.n_hf_in)


def _pick(env, noise, ok, on, off, rise, first, last=None, keep_untimed=False):
    """Strongest signal in rows first..last: (row where it began, envelope with noise removed), or None.

    It begins where the envelope last passed `rise` times its own peak. "Twice the noise" would time strong signals
    at quiet stations on weak early waves, and the fit to one wave speed is then lost (checked on real events).
    A signal that rose from the noise before `first`, or right after a gap, has no usable start: it is dropped, or kept with
    row nan if keep_untimed.
    """
    r = np.where(ok, env / noise, 0.0)[:last]
    first = max(0, first)
    if first >= r.size:
        return None
    m = first + int(np.argmax(r[first:]))
    if r[m] < on:
        return None
    amp = float(np.sqrt(env[m] ** 2 - noise[m] ** 2))
    below = np.flatnonzero(r[:m] < off)
    b = int(below[-1]) + 1 if below.size else 0
    if b < first or b == 0 or not ok[b - 1]:
        return (np.nan, amp) if keep_untimed else None
    low = np.flatnonzero(env[b:m] < rise * env[m])
    return b + (int(low[-1]) + 1 if low.size else 0), amp
