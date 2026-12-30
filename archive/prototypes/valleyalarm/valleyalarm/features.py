"""One station: raw vertical ground velocity in, one row of features per second out.

Everything here is causal. Row k uses samples with time < k and nothing later, and the result does not
depend on how the data were cut into packets. Both properties are tested, because a replay is only worth
something if it cannot see the future.

Two bands are kept:
  lp  long period (default 0.015-0.06 Hz): the push and brake of a large moving mass
  hf  short period (default 3-8 Hz): rock hitting rock, and ordinary earthquakes
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

COLUMNS = ("lp", "lp_env", "lp_noise", "hf", "hf_env", "hf_noise")


@dataclass(frozen=True)
class FeatureConfig:
    lp_band: tuple = (0.015, 0.06)  # Hz
    hf_band: tuple = (3.0, 8.0)     # Hz
    lp_order: int = 3
    hf_order: int = 3
    lp_env_s: int = 20              # trailing RMS window
    hf_env_s: int = 5
    noise_s: int = 1800             # length of the noise window
    noise_lag_s: int = 180          # noise window ends this long ago, so a slow event does not hide itself
    noise_step_s: int = 60          # noise level is refreshed on whole minutes
    min_noise_rows: int = 600
    warm_s: int = 180               # filters settle for this long after a start or a gap
    max_interp_s: float = 2.0       # shorter gaps are bridged by a straight line
    dead_s: int = 5                 # this many seconds of identical samples means a dead channel


class StationFeatures:
    def __init__(self, fs: float, cfg: FeatureConfig = FeatureConfig()):
        self.fs = float(fs)
        self.cfg = cfg
        hi = min(cfg.hf_band[1], 0.45 * fs)
        self._sos_lp = butter(cfg.lp_order, cfg.lp_band, btype="band", fs=fs, output="sos")
        self._sos_hf = butter(cfg.hf_order, (cfg.hf_band[0], hi), btype="band", fs=fs, output="sos")
        self.t0 = None              # epoch second of row 0
        self._n = 0
        self._buf = {c: np.full(4096, np.nan) for c in COLUMNS}
        self._okb = np.zeros(4096, bool)
        self._settled = np.zeros(4096, bool)
        self._avail = np.zeros(4096)
        self._ref = None            # time of sample 0 of the current unbroken segment
        self._cnt = 0               # samples seen in the current segment
        self._last = 0.0
        self._warm_until = -np.inf
        self._hold = np.empty(0)    # hf samples of the unfinished second
        self._hold_lp = np.nan
        self._noise = (np.nan, np.nan)
        self._dead_until = -np.inf
        self._dead_spans = []
        self.dropped_samples = 0
        self.gaps = 0

    # ---- public view -------------------------------------------------------------------------------------
    def __len__(self):
        return self._n

    def col(self, name):
        return self._okb[:self._n] if name == "ok" else self._buf[name][:self._n]

    @property
    def avail(self):
        """Wall-clock time at which each row became known (never decreases)."""
        return self._avail[:self._n]

    @property
    def times(self):
        return self.t0 + np.arange(self._n)

    # ---- input -------------------------------------------------------------------------------------------
    def push(self, t0: float, data, t_avail: float | None = None):
        """Add samples starting at epoch time t0. t_avail is when they arrived (default: at once)."""
        x = np.asarray(data, float)
        if x.size == 0:
            return
        bad = ~np.isfinite(x)
        if bad.any():               # treat bad samples as missing: push the finite runs one by one
            edges = np.flatnonzero(np.diff(np.r_[True, bad, True].astype(int)))
            for a, b in zip(edges[::2], edges[1::2]):
                self.push(t0 + a / self.fs, x[a:b], t_avail)
            return
        if self._ref is not None:
            expected = self._ref + self._cnt / self.fs
            late = int(round((expected - t0) * self.fs))
            if late > 0:            # overlap or an old packet: keep only what is new
                cut = min(late, x.size)
                self.dropped_samples += cut
                x = x[cut:]
                if x.size == 0:
                    return
            elif late < 0:
                miss = -late
                if miss / self.fs <= self.cfg.max_interp_s:
                    x = np.r_[np.linspace(self._last, x[0], miss + 2)[1:-1], x]
                else:
                    self.gaps += 1
                    self._ref = None
        if self._ref is None:
            self._start(t0, x[0])
        self._process(x, t_avail)

    # ---- internals ---------------------------------------------------------------------------------------
    def _start(self, t0, first):
        self._ref, self._cnt = float(t0), 0
        # start the filters as if the first value had been there for ever, so an offset makes no step
        self._z_lp = sosfilt_zi(self._sos_lp) * first
        self._z_hf = sosfilt_zi(self._sos_hf) * first
        self._hold = np.empty(0)
        self._hold_lp = np.nan
        self._still_since = float(t0)
        self._warm_until = t0 + self.cfg.warm_s
        if self.t0 is None:
            self.t0 = int(np.floor(t0 + 1e-6)) + 1

    def _process(self, x, t_avail):
        self._watch_for_dead_channel(x)
        self._last = x[-1]
        lp, self._z_lp = sosfilt(self._sos_lp, x, zi=self._z_lp)
        hf, self._z_hf = sosfilt(self._sos_hf, x, zi=self._z_hf)
        i = self._cnt + np.arange(x.size)
        self._cnt += x.size
        # second k owns samples with k-1 <= time < k
        sec = np.floor(self._ref + i / self.fs + 1e-6).astype(np.int64) + 1
        h = np.r_[self._hold, hf]
        first_sec = sec[0] if self._hold.size == 0 else self._hold_sec
        s = np.r_[np.full(self._hold.size, first_sec), sec]
        l_ = np.r_[np.full(self._hold.size, self._hold_lp), lp]
        end_t = self._ref + (self._cnt - 1) / self.fs
        # a second is complete as soon as the next sample could only belong to a later one
        complete_to = int(np.floor(end_t + 1.0 / self.fs + 1e-6))
        starts = np.flatnonzero(np.r_[True, np.diff(s) > 0])
        ends = np.r_[starts[1:], s.size]
        secs = s[starts]
        done = secs <= complete_to
        n_done = int(done.sum())
        if n_done:
            sq = np.add.reduceat(h * h, starts)[:n_done]
            rows_hf = np.sqrt(sq / (ends - starts)[:n_done])
            rows_lp = l_[ends[:n_done] - 1]
            self._add_rows(secs[:n_done], rows_lp, rows_hf, end_t if t_avail is None else t_avail)
            keep = starts[n_done] if n_done < starts.size else s.size
        else:
            keep = 0
        if self._dead_spans:
            self._dead_until = self._dead_spans[-1][1]
        self._hold = h[keep:]
        if self._hold.size:
            self._hold_sec = int(s[keep])
            self._hold_lp = l_[-1]

    def _watch_for_dead_channel(self, x):
        """Identical samples for dead_s seconds: not ok until warm_s after the channel moves again."""
        moved = np.flatnonzero(np.diff(np.r_[self._last if self._cnt else np.nan, x]) != 0)
        t = self._ref + (self._cnt + moved) / self.fs
        stops = np.r_[self._still_since, t]
        still = np.diff(np.r_[stops, self._ref + (self._cnt + x.size - 1) / self.fs])
        self._dead_spans = [(stops[k] + self.cfg.dead_s, stops[k] + still[k] + self.cfg.warm_s)
                            for k in np.flatnonzero(still >= self.cfg.dead_s)]
        self._still_since = float(stops[-1])

    def _grow(self, n):
        size = self._okb.size
        if n <= size:
            return
        new = max(n, 2 * size)
        for c in COLUMNS:
            b = np.full(new, np.nan)
            b[:self._n] = self._buf[c][:self._n]
            self._buf[c] = b
        for name in ("_okb", "_settled", "_avail"):
            old = getattr(self, name)
            b = np.zeros(new, old.dtype)
            b[:self._n] = old[:self._n]
            setattr(self, name, b)

    def _add_rows(self, secs, lp, hf, t_avail):
        c = self.cfg
        good = secs >= self.t0 + self._n        # never rewrite a row that was already published
        if not good.any():
            return
        secs, lp, hf = secs[good], lp[good], hf[good]
        a, b = self._n, int(secs[-1] - self.t0) + 1
        self._grow(b)
        B, ok = self._buf, self._okb
        ok[a:b] = False
        idx = secs - self.t0
        B["lp"][idx], B["hf"][idx] = lp, hf
        self._avail[a:b] = np.maximum(np.maximum(t_avail, secs[-1] if t_avail is None else t_avail),
                                      self._avail[a - 1] if a else -np.inf)
        self._n = b
        lp_env = _trailing_rms(B["lp"], a, b, c.lp_env_s)
        hf_env = _trailing_rms(B["hf"], a, b, c.hf_env_s)
        B["lp_env"][a:b], B["hf_env"][a:b] = lp_env, hf_env
        t = self.t0 + np.arange(a, b)
        settled = (t > self._warm_until) & np.isfinite(lp_env) & np.isfinite(hf_env) & (lp_env > 0) & (hf_env > 0)
        settled &= t > self._dead_until                     # still recovering from an earlier packet
        for t_dead, t_back in self._dead_spans:
            settled &= ~((t > t_dead) & (t <= t_back))
        # rows before the current segment (inside a gap) are NaN and so never settled
        self._settled[a:b] = settled
        ok[a:b] = settled
        self._levels(a, b)
        ok[a:b] &= np.isfinite(B["lp_noise"][a:b])

    def _levels(self, a, b):
        """Noise level: median of the envelope over a long window that ended noise_lag_s ago."""
        c, B = self.cfg, self._buf
        k = a
        while k < b:
            minute = (self.t0 + k) // c.noise_step_s * c.noise_step_s
            if self.t0 + k == minute or k == 0:
                j1 = max(0, minute - self.t0 - c.noise_lag_s)
                j0 = max(0, j1 - c.noise_s)
                use = self._settled[j0:j1]
                if use.sum() >= c.min_noise_rows:
                    self._noise = (float(np.median(B["lp_env"][j0:j1][use])),
                                   float(np.median(B["hf_env"][j0:j1][use])))
                elif j1 - j0 > 0 and use.sum() == 0:
                    self._noise = (np.nan, np.nan)
            e = min(b, minute + c.noise_step_s - self.t0)
            B["lp_noise"][k:e], B["hf_noise"][k:e] = self._noise
            k = e


def _trailing_rms(col, a, b, n):
    """RMS of rows k-n+1..k for k in [a, b). NaN if any row in the window is missing."""
    lo = max(0, a - n + 1)
    x = col[lo:b]
    out = np.full(b - a, np.nan)
    if x.size >= n:
        r = np.sqrt(np.convolve(x * x, np.ones(n) / n, "valid"))
        out[-r.size:] = r           # r.size <= b - a by construction of lo
    return out
