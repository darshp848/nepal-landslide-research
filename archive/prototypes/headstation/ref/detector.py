"""Plain Python reference of the head station's detector (floating point, no tricks).

It follows docs/DETECTOR.md and settings.json, not the C code. Input: converter codes at 175 a second.
Output: a list of alarms. scipy does the filtering only because pure Python would take hours.
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

SETTINGS = json.loads((Path(__file__).resolve().parents[1] / "settings.json").read_text())


def butterworth2(kind, f0, fs):
    k = math.tan(math.pi * f0 / fs)
    n = 1 / (1 + math.sqrt(2) * k + k * k)
    b = [n, -2 * n, n] if kind == "high" else [k * k * n, 2 * k * k * n, k * k * n]
    return b, [1, 2 * (k * k - 1) * n, (1 - math.sqrt(2) * k + k * k) * n]


class Loudness:
    """Codes in, one loudness value (RMS in nm/s, 1 to 12 Hz) for each whole second out."""

    def __init__(self, s=SETTINGS):
        self.fs = s["sensor"]["samples_per_second"]
        self.nm = s["sensor"]["nm_s_per_code"]
        self.stages = [butterworth2("high", s["band"]["low_hz"], self.fs),
                       butterworth2("low", s["band"]["high_hz"], self.fs)]
        self.state = [np.zeros(2), np.zeros(2)]
        self.rest = np.zeros(0)

    def push(self, codes):
        x = np.asarray(codes, float)
        for i, (b, a) in enumerate(self.stages):
            x, self.state[i] = lfilter(b, a, x, zi=self.state[i])
        x = np.concatenate([self.rest, x])
        n = len(x) // self.fs
        self.rest = x[n * self.fs:]
        return np.sqrt((x[:n * self.fs].reshape(n, self.fs) ** 2).mean(axis=1)) * self.nm


class NoiseHistory:
    """Median loudness of the past 30 days, from one-minute means in bins of 1/8 octave."""

    def __init__(self, days, unit):
        self.days, self.unit = days, unit   # unit: nm/s that count as 1, so that the bins match the firmware's
        self.hist = [np.zeros(160, int)]
        self.minutes_today = self.minutes = 0
        self.median = 0.0

    def add(self, nm):
        k = int(math.floor(8 * (math.log2(max(nm / self.unit, 1e-9)) - 3)))
        self.hist[-1][min(max(k, 0), 159)] += 1
        self.minutes += 1
        self.minutes_today += 1
        if self.minutes_today == 1440:
            self.hist = self.hist[-self.days:] + [np.zeros(160, int)]
            self.minutes_today = 0
        total = np.sum(self.hist, axis=0)
        k = int(np.argmax(np.cumsum(total) * 2 >= total.sum()))
        self.median = 2 ** ((k + 0.5) / 8 + 3) * self.unit


class Detector:
    def __init__(self, s=SETTINGS):
        self.s = s
        self.r = []            # loudness of every second
        self.loud = []         # was it loud?
        self.history = NoiseHistory(s["background"]["days"], s["sensor"]["nm_s_per_code"] / s["sensor"]["prescale"])
        self.minutes = []
        self.minute = []
        self.episode = None
        self.last_alarm = None
        self.alarms = []
        self.met = []          # every second in which the rule was met
        self.episodes = []     # for the reports only

    def recent(self):
        last = sorted(self.minutes[-self.s["background"]["recent_min"]:])
        return last[(len(last) - 1) // 2] if last else 0.0

    def jump(self, t):
        """How many times louder than two seconds ago, or than the usual noise if that is more."""
        before = max(self.r[t - 2] if t >= 2 else self.r[t], self.history.median, self.recent())
        return self.r[t] / before if before > 0 else math.inf

    def note_jump(self, e, t):
        sh = self.s["shape"]
        if self.r[t] < e["limit"]:
            return
        j = self.jump(t)
        if j >= sh["sharp_jump"]:
            e["sharp"] = max(e["sharp"], self.r[t])
        if j >= sh["wave_jump"]:
            if e["first"] is None:
                if t - e["onset"] <= sh["first_wave_within_s"]:
                    e["first"] = (t, self.r[t])
            elif sh["second_wave_min_s"] <= t - e["first"][0] <= sh["second_wave_max_s"]:
                e["second"] = max(e["second"], self.r[t])

    def second(self, r):
        s, sh, ep = self.s, self.s["shape"], self.s["episode"]
        t = len(self.r)
        self.r.append(r)
        threshold = max(s["loud"]["times_background"] * self.history.median,
                        s["loud"]["times_recent"] * self.recent(), 1000 * s["loud"]["at_least_um_s"])
        learning = self.history.minutes < s["background"]["learn_min"]
        e = self.episode
        loud = not learning and r >= (e["limit"] if e else threshold)
        self.loud.append(loud)
        alarm = False
        if e is None and loud:
            lately = [k for k in range(max(0, t - ep["start_window"] + 1), t + 1)
                      if self.loud[k] and k > self.blind_until]
            if len(lately) >= ep["start_loud"]:
                e = self.episode = dict(onset=lately[0], limit=threshold, peak=0.0, first=None, second=0.0, sharp=0.0,
                                        quiet=0, begin=t, top_best=0, loud_best=0, quake=False, alarm=None,
                                        told=self.last_alarm is not None and t - self.last_alarm < ep["merge_s"])
                for k in range(e["onset"], t):
                    e["peak"] = max(e["peak"], self.r[k])
                    self.note_jump(e, k)
        if e is not None:
            e["peak"] = max(e["peak"], r)
            self.note_jump(e, t)
            # Loud seconds of the last 20, not counting an earlier episode.
            n_loud = sum(self.loud[k] for k in range(max(self.blind_until + 1, t - s["duration"]["out_of_s"] + 1, 0), t + 1))
            top = sum(self.r[k] >= sh["top_fraction"] * e["peak"]
                      for k in range(max(e["onset"], t - sh["top_window_s"] + 1), t + 1))
            small = sh["jump_fraction"] * e["peak"]
            quake = (e["sharp"] > 0 and e["sharp"] >= small) or \
                    (e["first"] is not None and e["second"] > 0 and e["first"][1] >= small and e["second"] >= small)
            collapse = n_loud >= s["duration"]["loud_s"] and top >= sh["top_need_s"] and \
                (not quake or top >= sh["override_top_s"])
            e["top_best"], e["loud_best"] = max(e["top_best"], top), max(e["loud_best"], n_loud)
            e["quake"] = quake
            if collapse:
                self.met.append(t)
                if not e["told"]:
                    alarm = True
                    e["alarm"] = t
                    self.alarms.append(dict(t=t, onset=e["onset"], peak_um_s=e["peak"] / 1000,
                                            background_um_s=self.history.median / 1000, top_s=top, by_override=bool(quake)))
                e["told"] = True
                self.last_alarm = t
            e["quiet"] = 0 if loud else e["quiet"] + 1
            if e["quiet"] >= ep["end_quiet_s"] or t - e["onset"] >= ep["max_s"]:
                e["end"] = t
                self.episodes.append(e)
                self.episode = None
                self.blind_until = t
        self.minute.append(r)
        if len(self.minute) == 60:
            m = sum(self.minute) / 60
            self.minute = []
            self.minutes.append(m)
            self.history.add(m)
        return alarm

    blind_until = -1


def run(codes):
    """All alarms in one recording."""
    d = Detector()
    for r in Loudness().push(codes):
        d.second(float(r))
    return d
