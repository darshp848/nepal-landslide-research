"""Sites beside the river: sensors that measure the flow, and sites that merely report regularly.

Keys that can lift level 1 to level 2:
  measured  a sensor stays above its limit for hold_s seconds, at a time the flow could be there
  silence   a site that reported regularly stops, at a time the flow could be there, and sites the flow
            cannot have reached are still talking
Without level 1 only two measuring sensors, one after the other down the same valley, count.
"""
from __future__ import annotations

import numpy as np

from .arrivals import table_minutes


class Site:
    def __init__(self, sensor, rule, places):
        self.s, self.V = sensor, rule.valley
        self.table_s = 60 * table_minutes(sensor.zone, sensor.km, places)
        self.t0 = None
        self.n = 0
        self.val = np.full(1024, np.nan)
        self.avail = np.empty(0)                # arrival times of all reports, only ever growing
        self._av, self._tm = [], []
        self.held = np.zeros(1024, bool)
        self.above = np.zeros(1024, bool)
        self._done = 0
        self.msgs = []                          # (time, level, state, usable) from units that decide for themselves
        self._state = None
        self._level = np.nan
        self.interval = sensor.interval_s

    # ---- input ---------------------------------------------------------------------------------------------
    def row(self, t, value, t_avail):
        k = int(round(t))
        if self.t0 is None:
            self.t0 = k
        i = k - self.t0
        self._av.append(t_avail)
        self._tm.append(t)
        if self.s.kind == "heartbeat" or i < self.n:
            return
        if i >= self.val.size:
            for name, fill in (("val", np.nan), ("held", False), ("above", False)):
                old = getattr(self, name)
                new = np.full(max(i + 1, 2 * old.size), fill, old.dtype)
                new[:old.size] = old
                setattr(self, name, new)
        self.val[i] = value
        self.n = i + 1

    def message(self, m, t_avail):
        self._av.append(t_avail)
        self._tm.append(m["time"])
        self.interval = m["interval"]
        state = m["state"]
        if state == "FLOW" and self._state not in (None, "FLOW"):
            state = "FLOW-START"                # the unit was talking and calm before, so this is a new signal
        self._state = m["state"]
        self.msgs.append((m["time"], m["level"], state, m["usable"]))

    # ---- flow, measured --------------------------------------------------------------------------------------
    @property
    def hold(self):
        return self.V.stage_hold_s if self.s.kind == "stage" else self.V.hold_s

    def _update(self):
        """Mark rows whose last hold+5 seconds hold enough values above the limit. Causal."""
        V, a, b = self.V, self._done, self.n
        k = a
        while k < b:
            minute = (self.t0 + k) // 60 * 60
            if self.t0 + k == minute or k == 0:
                j1 = max(0, minute - self.t0 - V.noise_lag_s)
                x = self.val[max(0, j1 - V.noise_s):j1]
                x = x[np.isfinite(x)]
                self._level = float(np.median(x)) if x.size >= 60 else np.nan
            e = min(b, minute + 60 - self.t0)
            v = self.val[k:e]
            with np.errstate(invalid="ignore"):
                self.above[k:e] = (v - self._level >= V.stage_rise_m) if self.s.kind == "stage" else (v >= V.ratio * self._level)
            k = e
        w = self.hold + 5
        lo = max(0, a - w + 1)
        c = np.cumsum(np.r_[0, self.above[lo:b]])
        i = np.arange(a, b) - lo + 1
        self.held[a:b] = c[i] - c[np.maximum(i - w, 0)] >= self.hold
        self._done = b

    def flow_between(self, t_from, t_to):
        """Start of the first sustained signal after t_from that is growing, or None.

        The collapse shakes this sensor long before the flow gets there. Shaking fades, a flow grows, so a
        geophone signal counts only where it is `regrow` times its own lowest 10 s average since t_from.
        """
        if self.n > self._done:
            self._update()
        best = None
        if self.n:
            a, b = max(0, int(np.ceil(t_from - self.t0))), min(self.n, int(t_to - self.t0) + 1)
            if b - a >= self.hold:
                above = self.above[a:b]
                if self.s.kind == "geophone":
                    above = above & self._regrown(self.val[a:b])
                w = self.hold + 5
                c = np.cumsum(np.r_[0, above])
                i = np.arange(1, b - a + 1)
                k = np.flatnonzero(c[i] - c[np.maximum(i - w, 0)] >= self.hold)
                if k.size:
                    lo = max(0, int(k[0]) - w + 1)
                    best = float(self.t0 + a + lo + np.argmax(above[lo:k[0] + 1]))
        low = np.inf
        for t, level, new, usable in self.msgs:
            if not t_from <= t <= t_to or not usable:
                continue
            level = np.nan if level is None else level
            if new == "FLOW-START" or (new == "FLOW" and level >= self.V.regrow * low):
                if best is None or t < best:
                    best = t
                break
            low = np.fmin(low, level)
        return best

    def _regrown(self, v):
        v = np.where(np.isfinite(v), v, np.inf)         # a missing second is neither low nor a proof of growth
        m = np.convolve(np.r_[np.full(9, np.inf), np.minimum(v, 1e12)], np.ones(10) / 10, "valid") if v.size else v
        return (v >= self.V.regrow * np.minimum.accumulate(m)) & np.isfinite(v)

    def new_flow(self, t_now, back_s=3600):
        """Start of the latest sustained signal that began in the last hour, whatever the reason."""
        if self.n > self._done:
            self._update()
        t = [m[0] for m in self.msgs if m[0] > t_now - back_s and m[2] == "FLOW-START" and m[3]]
        if self.n:
            a = max(1, int(t_now - back_s - self.t0))
            h = self.held[a - 1:self.n]
            up = np.flatnonzero(h[1:] & ~h[:-1])
            if up.size:
                j = a + int(up[-1])
                lo = max(0, j - self.hold - 4)
                t.append(float(self.t0 + lo + np.argmax(self.above[lo:j + 1])))
        return max(t) if t else None

    # ---- alive or silent ---------------------------------------------------------------------------------------
    @property
    def quiet_after(self):
        return max(self.V.stale_s, self.V.silence_factor * self.interval)

    def last_report(self):
        return self._av[-1] if self._av else -np.inf

    def silent(self, now):
        return bool(self._av) and now - self._av[-1] > self.quiet_after

    def was_regular(self):
        """Enough reports in the stretch before the last one."""
        k = self.V.min_reports
        return len(self._av) >= k and self._av[-1] - self._av[-k] <= 1.5 * k * max(self.interval, 1)

    def window(self, t0):
        """Earliest and latest time a flow from a collapse at t0 could be here."""
        return t0 + max(self.V.min_wait_s, self.V.fast_factor * self.table_s), t0 + self.V.slow_factor * self.table_s


def silence_key(sites, zones, t0, now):
    """First site whose silence fits the flow, with the reason; or (None, why not)."""
    hush = [s for s in sites if s.silent(now) and s.was_regular()]
    for s in sorted(hush, key=lambda q: q.s.km):
        if s.s.zone not in zones:
            continue
        early, late = s.window(t0)
        gone = s.last_report() - s.s.latency_s
        if not (early - s.interval <= gone <= late):
            continue
        others = [o for o in hush if o is not s and abs(o.last_report() - s.last_report()) <= s.V.outage_s + max(o.interval, s.interval)
                  and (o.s.zone != s.s.zone or o.last_report() - o.s.latency_s < o.window(t0)[0] - o.interval)]
        if others:
            return None, "sites the flow cannot have reached fell silent as well: " + ", ".join(o.s.code for o in others)
        return s, "silent"
    return None, ""


def order_key(sites, now, speed_ms):
    """Two measuring sensors in one valley, upper one first, at a speed a flow can have."""
    on = [(s, s.new_flow(now)) for s in sites if s.s.kind != "heartbeat"]
    on = [(s, t) for s, t in on if t is not None]
    for a, ta in on:
        for b, tb in on:
            if a.s.zone == b.s.zone and b.s.km > a.s.km and tb > ta:
                v = (b.s.km - a.s.km) * 1000 / (tb - ta)
                if speed_ms[0] <= v <= speed_ms[1]:
                    return a, ta, b, tb, v
    return None
