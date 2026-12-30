#!/usr/bin/env python3
"""sim2.py - corrected early-warning observation simulation (track forecastsim). Replaces sim.py, which is unchanged.

    python sim2.py settings                      write settings_sim2.json from prior.json and print its SHA-256
    python sim2.py run   --n 2000 --out DIR [--scenarios a,b] [--chunk 500] [--budget-s 6000]   (restartable)
    python sim2.py merge --out DIR               thresholds on even slopes, performance on odd slopes, bootstrap

Needs numpy and numba. Units: mm, days.

POPULATIONS  Both carry the same background creep, season and arrested accelerations ("episodes", same law as a real
  run-up until they stop). Failing slopes add v0*(T/tau)^p, tau = tf - t. The stress scenario adds monsoon pulses, steps
  and a fast-ice subgroup to the CREEPING slopes only.
OBSERVATION  Acquisition j has a position error e_j ~ N(0, s_j^2), s_j = sigma/sqrt(2) * (monsoon factor). A pair is the
  difference of two acquisitions, so errors telescope through multi-pair spans. A pair whose true LOS change exceeds
  lim = grad_factor*wavelength/4 has no usable phase. It is then tried with offset tracking (own noise; kept only if the
  MEASURED value is >= ot_min). If that fails: alias_mode 0 = rejected (default), 1 = analyst knows the lower bound
  (optimistic), 2 = unwrapped to the wrong cycle and believed (pessimistic).
EVIDENCE  S_k = max over 1, 2, 4-pair spans (<= 48 d) of span velocity / max(baseline, 2 * real span velocity noise).
  Baseline = median pair velocity 400..30 d earlier (>= 4 pairs), refreshed every 10 d. E_k = min(S_k, S_k-1), and only
  if the two are <= persist_gap_d apart.
ALARM STATE MACHINE (one function, both populations, all sensors)  ON at the first E >= K after warm-up; stays on until
  hold_d days pass without new evidence E >= K; the next evidence after that is a new onset. Nothing reads tf.
TWO TIER  Watch opens on one satellite S >= Kw, closes watch_hold_d after the last such value. Ground sensor installed
  deploy_d after opening. It measures noisy positions every ground_step_d; 24 h velocity uses only positions taken after
  installation; two consecutive evaluations must exceed Kr. Reference velocity = satellite baseline known when the
  watch opened, not below 2 * ground velocity noise.
SCORING  Warned >= L days ahead = an alarm ONSET in [tf-90, tf-L]. The same rule is applied (i) to creeping slopes at a
  random pseudo-failure time and (ii) to the same failing slopes one year earlier: that is the chance level.
RANDOM NUMBERS  splitmix64 streams keyed by (seed, scenario, population, slope number, sensor stream), so results do not
  depend on chunking, order, threads or subset.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import time

import numpy as np
from numba import njit, prange

YEAR = 365.0
HERE = os.path.dirname(os.path.abspath(__file__))
U = np.uint64
GOLD, M1, M2 = U(0x9E3779B97F4A7C15), U(0xBF58476D1CE4E5B9), U(0x94D049BB133111EB)
S30, S27, S31, S11 = U(30), U(27), U(31), U(11)

# scenario parameter vector --------------------------------------------------------------------------------------
PR = ["alpha_mean", "alpha_sd", "alpha_min", "alpha_max", "T_median_d", "T_sigma_ln", "v0_median_mm_d", "v0_sigma_ln",
      "v0_max", "season_amp_max", "p_visible_both", "p_visible_one", "los_min", "los_max", "episode_rate_per_yr",
      "episode_R_median", "episode_R_sigma_ln", "episode_decay_median_d", "grad_factor", "alias_mode", "snow0", "snow1",
      "mon0", "mon1", "t_end_d", "warmup_d", "horizon_d", "hold_d", "persist_gap_d", "watch_hold_d", "bridge_d",
      "max_span_pairs", "sat_noise_mult", "fail_episodes", "pulse_rate_per_yr", "pulse_R_median", "pulse_R_sigma_ln",
      "pulse_decay_d", "pulse_bad_d", "pulse_noise_mult", "pulse_dropout", "step_rate_per_yr", "step_median_mm",
      "step_sigma_ln", "ice_fraction", "ice_v0_median_mm_d", "ice_v0_sigma_ln", "ground_step_d"]
(AM, ASD, AMIN, AMAX, TM, TS, V0M, V0S, V0X, SAX, PV2, PV1, LMIN, LMAX, ER, ERM, ERS, EDEC, GRAD, ALIAS, SN0, SN1, MO0,
 MO1, TEND, WARM, HOR, HOLD, GAP, WHOLD, BRIDGE, MSP, NMUL, FEP, PUR, PURM, PURS, PUDEC, PUBAD, PUNM, PUDR, STR, STM,
 STS, ICEF, ICEV, ICES, GSTEP) = range(len(PR))
SEN = ["wavelength_mm", "sigma_mm", "snow_dropout", "monsoon_noise_factor", "monsoon_dropout", "ot_min_mm",
       "ot_sigma_mm", "ground"]


# ---------------------------------------------------------------------------------------------- random numbers
def h64(*parts):
    return U(int.from_bytes(hashlib.blake2b("|".join(map(str, parts)).encode(), digest_size=8).digest(), "little"))


@njit(cache=True)
def mix(z):
    z = (z ^ (z >> S30)) * M1
    z = (z ^ (z >> S27)) * M2
    return z ^ (z >> S31)


@njit(cache=True)
def key(base, i, tag):
    return mix(mix(base ^ mix(U(i) + GOLD)) ^ tag)


@njit(cache=True)
def uni(s):
    s[0] = s[0] + GOLD
    return float(mix(s[0]) >> S11) * 1.1102230246251565e-16


@njit(cache=True)
def gau(s):
    a = 1.0 - uni(s)
    return np.sqrt(-2.0 * np.log(a)) * np.cos(2 * np.pi * uni(s))


# ---------------------------------------------------------------------------------------------- one slope: true motion
@njit(cache=True)
def draw_p(s, pr):
    a = min(max(pr[AM] + pr[ASD] * gau(s), pr[AMIN]), pr[AMAX])
    p = 1.0 / (a - 1.0)
    return 1.001 if abs(p - 1.0) < 1e-3 else p


@njit(cache=True)
def G(tau, tau0, p):
    return (tau ** (1 - p) - tau0 ** (1 - p)) / (p - 1)


@njit(cache=True)
def ep_row(p, T, R, tdec, ts):
    """Arrested episode -> (p, T^p, R, tdec, tstop, tau_stop, tau_start, total rise)."""
    tau_stop = T / R ** (1 / p)
    tau_start = min(T / 0.05 ** (1 / p), tau_stop + 400.0)
    tau_start = max(tau_start, tau_stop)
    return np.array([p, T ** p, R, tdec, ts, tau_stop, tau_start, T ** p * G(tau_stop, tau_start, p)])


@njit(cache=True)
def draw_slope(base, i, fail, pr):
    """P = v0, season amp, doy0, vis0, vis1, los0, los1, tf (inf if creeping), p, T, reference time, is_ice"""
    s = np.array([key(base, i, U(1))])
    P = np.zeros(12)
    P[0] = min(max(pr[V0M] * np.exp(pr[V0S] * gau(s)), 1e-4), pr[V0X])
    P[1] = uni(s) * pr[SAX]
    P[2] = uni(s) * YEAR
    u = uni(s)
    P[3] = 1.0 if u < pr[PV2] + pr[PV1] else 0.0
    P[4] = 1.0 if (u < pr[PV2]) or (pr[PV2] + pr[PV1] <= u < pr[PV2] + 2 * pr[PV1]) else 0.0
    P[5] = pr[LMIN] + (pr[LMAX] - pr[LMIN]) * uni(s)
    P[6] = pr[LMIN] + (pr[LMAX] - pr[LMIN]) * uni(s)
    P[10] = pr[TEND] - 12.0 * uni(s)
    P[8] = draw_p(s, pr)
    P[9] = pr[TM] * np.exp(pr[TS] * gau(s))
    P[7] = P[10] if fail else np.inf
    ui, gi = uni(s), gau(s)
    if (not fail) and ui < pr[ICEF]:
        P[11] = 1.0
        P[0] = min(pr[ICEV] * np.exp(pr[ICES] * gi), 500.0)
    # arrested episodes: Poisson process over [0, t_end + 400] so that rises towards a later stop are included
    s = np.array([key(base, i, U(2))])
    ep = np.zeros((64, 8))
    n = 0
    rate = pr[ER] / YEAR if ((not fail) or pr[FEP] > 0) else 0.0
    t = 0.0
    while rate > 0 and n < 64:
        t += -np.log(1.0 - uni(s)) / rate
        p = draw_p(s, pr)
        T = pr[TM] * np.exp(pr[TS] * gau(s))
        R = pr[ERM] * np.exp(pr[ERS] * gau(s))
        td = pr[EDEC] * np.exp(0.7 * gau(s))
        if t > pr[TEND] + 400.0:
            break
        ep[n] = ep_row(p, T, R, td, t)
        n += 1
    # stress: monsoon pulses (time, R, decay) and permanent steps (time, mm); creeping slopes only
    s = np.array([key(base, i, U(3))])
    pu = np.zeros((64, 3))
    m = 0
    if (not fail) and pr[PUR] > 0:
        for y in range(-1, int(pr[TEND] / YEAR) + 2):
            t = pr[MO0]
            while m < 64:
                t += -np.log(1.0 - uni(s)) * (pr[MO1] - pr[MO0]) / pr[PUR]
                R = pr[PURM] * np.exp(pr[PURS] * gau(s))
                if t > pr[MO1]:
                    break
                tt = y * YEAR + t - P[2]
                if 0 < tt < pr[TEND]:
                    pu[m, 0], pu[m, 1], pu[m, 2] = tt, R, pr[PUDEC]
                    m += 1
    st = np.zeros((32, 2))
    q = 0
    t = 0.0
    while (not fail) and pr[STR] > 0 and q < 32:
        t += -np.log(1.0 - uni(s)) * YEAR / pr[STR]
        z = pr[STM] * np.exp(pr[STS] * gau(s))
        if t > pr[TEND]:
            break
        st[q, 0], st[q, 1] = t, z
        q += 1
    return P, ep[:n], pu[:m], st[:q]


@njit(cache=True)
def disp(P, ep, pu, st, t):
    """True down-slope displacement at time t (mm), analytic."""
    v0 = P[0]
    w = 2 * np.pi / YEAR
    d = t + P[1] / w * (np.cos(w * P[2]) - np.cos(w * (t + P[2])))
    if P[7] < np.inf:
        tau = max(P[7] - t, 1e-3)
        d += P[9] ** P[8] * G(tau, P[7], P[8])
    for j in range(ep.shape[0]):
        e = ep[j]
        tfv = e[4] + e[5]
        if t >= e[4]:
            d += e[7] + e[2] * e[3] * (1.0 - np.exp(-(t - e[4]) / e[3]))
        elif tfv - t < e[6]:
            d += e[1] * G(tfv - t, e[6], e[0])
    for j in range(pu.shape[0]):
        if t > pu[j, 0]:
            d += pu[j, 1] * pu[j, 2] * (1.0 - np.exp(-(t - pu[j, 0]) / pu[j, 2]))
    d *= v0
    for j in range(st.shape[0]):
        if t >= st[j, 0]:
            d += st[j, 1]
    return d


@njit(cache=True)
def in_season(doy, a, b):
    if a == b:
        return False
    return (doy >= a or doy < b) if a > b else (a <= doy < b)


# ---------------------------------------------------------------------------------------------- one observation stream
@njit(cache=True)
def observe(P, ep, pu, st, sen, dt, off, geom, k, pr):
    """-> pair end times, S, E, baseline (down-slope units). Only usable evaluations are returned (S finite)."""
    ground = sen[7] > 0
    none = np.zeros(0)
    if (not ground) and P[3 + geom] == 0:
        return none, none, none, none
    los = 1.0 if ground else P[5 + geom]
    na = int(np.floor((pr[TEND] - off) / dt + 1e-9)) + 1
    s = np.array([k])
    # acquisitions
    ta, D, er, sj, zo = np.empty(na), np.empty(na), np.empty(na), np.empty(na), np.empty(na)
    good, snow = np.ones(na, np.bool_), np.zeros(na, np.bool_)
    for j in range(na):
        t = off + j * dt
        z, u, z2, u2 = gau(s), uni(s), gau(s), uni(s)          # always drawn: later draws never shift
        sg = sen[1] / np.sqrt(2.0)
        if not ground:
            sg *= pr[NMUL]
            doy = (t + P[2]) % YEAR
            snow[j] = in_season(doy, pr[SN0], pr[SN1])
            mons = in_season(doy, pr[MO0], pr[MO1])
            if mons:
                sg *= sen[3]
            if (snow[j] and u < sen[2]) or (mons and u < sen[4]):
                good[j] = False
            for q in range(pu.shape[0]):                       # bad data coincide with rain / melt pulses
                if pu[q, 0] <= t < pu[q, 0] + pr[PUBAD]:
                    sg *= pr[PUNM]
                    if u2 < pr[PUDR]:
                        good[j] = False
                    break
        ta[j], D[j], sj[j], er[j], zo[j] = t, disp(P, ep, pu, st, t) * los, sg, z * sg, z2
        if t >= P[7]:                                          # slope is gone
            good[j] = False
    # pairs
    pa, pb = np.empty(na, np.int64), np.empty(na, np.int64)
    pd, pv, pot = np.empty(na), np.empty(na), np.zeros(na, np.bool_)
    n, last = 0, -1
    lim = pr[GRAD] * sen[0] / 4.0
    for j in range(na):
        if not good[j]:
            if pr[BRIDGE] == 0:
                last = -1
            continue
        a, last = last, j
        if a < 0 or (pr[BRIDGE] > 0 and j - a > 1 and ta[j] - ta[a] > pr[BRIDGE] + 1e-9):
            continue
        dt_true = D[j] - D[a]
        d = dt_true + er[j] - er[a]
        ot = False
        if (not ground) and abs(dt_true) > lim:
            o = dt_true + zo[j] * sen[6]
            if abs(o) >= sen[5]:
                d, ot = o, True
            elif pr[ALIAS] == 0:
                continue
            elif pr[ALIAS] == 1:
                if snow[j]:
                    continue
                d = lim if dt_true > 0 else -lim
            else:
                d = (d + lim) % (2 * lim) - lim
        pa[n], pb[n], pd[n], pot[n] = a, j, d, ot
        pv[n] = d / (ta[j] - ta[a])
        n += 1
    if n < 5:
        return none, none, none, none
    # evidence
    tk, S, E, B = np.empty(n), np.empty(n), np.empty(n), np.empty(n)
    base, tbase, i0, i1 = np.nan, -1e9, 0, 0
    ps, pt, m = np.nan, -1e9, 0
    for q in range(n):
        t = ta[pb[q]]
        if t - tbase >= 10.0 - 1e-9:
            while ta[pb[i0]] < t - 400.0:
                i0 += 1
            i1 = max(i1, i0)
            while ta[pb[i1]] <= t - 30.0:
                i1 += 1
            base = np.median(pv[i0:i1]) if i1 - i0 >= 4 else np.nan
            tbase = t
        if np.isnan(base):
            continue
        best, tot, var, length = -np.inf, 0.0, 0.0, 0
        want = 1
        for r in range(q, -1, -1):
            if r < q and pb[r] != pa[r + 1]:
                break
            dur = t - ta[pa[r]]
            length += 1
            if length > pr[MSP] or (length > 1 and dur > 48.0 + 1e-9):
                break
            tot += pd[r]
            if pot[r]:
                var += (sen[6] ** 2)
            else:
                var += sj[pa[r]] ** 2 + sj[pb[r]] ** 2
                if r < q and not pot[r + 1]:
                    var -= 2 * sj[pb[r]] ** 2                  # shared acquisition cancels
            if length == want:
                want *= 2
                best = max(best, (tot / dur) / max(base, 2.0 * np.sqrt(max(var, 0.0)) / dur, 1e-9))
        tk[m], S[m], B[m] = t, best, base / los
        E[m] = min(best, ps) if t - pt <= pr[GAP] + 1e-9 else -np.inf
        ps, pt = best, t
        m += 1
    return tk[:m], S[:m], E[:m], B[:m]


# ---------------------------------------------------------------------------------------------- alarm state machine
LEADS = np.array([1.0, 3.0, 7.0, 14.0])


@njit(cache=True)
def close(k, onset, last, t1, ref, pr, nons, ton, lead, on, first):
    """Book one finished alarm (onset .. last evidence + hold)."""
    end = last + pr[HOLD]
    nons[k] += 1
    ton[k] += min(end, t1) - onset
    if onset < first[k]:
        first[k] = onset
    for w in range(2):
        r = ref - YEAR * w
        if r - pr[HOR] <= onset < r:
            lead[w, k] = max(lead[w, k], r - onset)
        for l in range(4):
            if onset <= r - LEADS[l] <= end:
                on[w, k] |= np.uint8(1 << l)


@njit(cache=True)
def feed(t, e, Ks, onset, last, t1, ref, pr, nons, ton, lead, on, first):
    """One evidence value for all thresholds. The only place where alarms start or stop."""
    for k in range(len(Ks)):
        if e < Ks[k]:
            break
        if last[k] < 0:
            onset[k] = t
        elif t - last[k] > pr[HOLD]:
            close(k, onset[k], last[k], t1, ref, pr, nons, ton, lead, on, first)
            onset[k] = t
        last[k] = t


@njit(cache=True)
def finish(onset, last, t1, ref, pr, nons, ton, lead, on, first):
    for k in range(len(onset)):
        if last[k] >= 0:
            close(k, onset[k], last[k], t1, ref, pr, nons, ton, lead, on, first)


@njit(cache=True)
def run_events(t, e, Ks, t0, t1, ref, pr, nons, ton, lead, on, first):
    onset, last = np.zeros(len(Ks)), np.full(len(Ks), -1.0)
    for i in range(len(t)):
        if t[i] < t0:
            continue
        if t[i] > t1:
            break
        feed(t[i], e[i], Ks, onset, last, t1, ref, pr, nons, ton, lead, on, first)
    finish(onset, last, t1, ref, pr, nons, ton, lead, on, first)


# ---------------------------------------------------------------------------------------------- one slope, all configs
@njit(cache=True)
def run_slope(P, ep, pu, st, kbase, i, pr, sens, s_sen, s_dt, s_off, s_geom, s_tag, c_st, c_lat, q_st, q_lat, q_dep,
              g_sen, g_lat, g_tag, Ks, Kw, o_n, o_t, o_l, o_s, o_f, w_n, w_t, w_f):
    nc, nq, nk, nw = c_st.shape[0], q_st.shape[0], len(Ks), len(Kw)
    t0, t1, ref = pr[WARM], min(P[7], pr[TEND]), P[10]
    obs = [observe(P, ep, pu, st, sens[s_sen[j]], s_dt[j], s_off[j], s_geom[j], key(kbase, i, s_tag[j]), pr)
           for j in range(len(s_sen))]
    # single tier
    for c in range(nc):
        n = 0
        for a in c_st[c]:
            if a >= 0:
                n += len(obs[a][0])
        t, e = np.empty(n), np.empty(n)
        n = 0
        for b in range(c_st.shape[1]):
            a = c_st[c, b]
            if a >= 0:
                m = len(obs[a][0])
                t[n:n + m] = obs[a][0] + c_lat[c, b]
                e[n:n + m] = obs[a][2]
                n += m
        o = np.argsort(t, kind="mergesort")                    # stable: ties never depend on later data
        run_events(t[o], e[o], Ks, t0, t1, ref, pr, o_n[c], o_t[c], o_l[c], o_s[c], o_f[c])
    # two tier
    x = np.zeros(0)
    step = pr[GSTEP]
    day = int(round(1.0 / step))
    ng = int(np.floor(pr[TEND] / step + 1e-9)) + 1
    v = np.zeros(0)
    gsig = g_sen[1]                                            # sd of a 24 h velocity (position sd = sigma/sqrt2)
    for c in range(nq):
        n = 0
        for a in q_st[c]:
            if a >= 0:
                n += len(obs[a][0])
        if n == 0:
            continue
        t, e, bb = np.empty(n), np.empty(n), np.empty(n)
        n = 0
        for b in range(q_st.shape[1]):
            a = q_st[c, b]
            if a >= 0:
                m = len(obs[a][0])
                t[n:n + m] = obs[a][0] + q_lat[c, b]
                e[n:n + m] = obs[a][1]
                bb[n:n + m] = obs[a][3]
                n += m
        o = np.argsort(t, kind="mergesort")                    # stable: ties never depend on later data
        for w in range(nw):
            onset, last = np.zeros(nk), np.full(nk, -1.0)
            cc = nc + c * nw + w
            open_t, last_w, ref_v = -1.0, -1.0, 0.0
            for h in range(n + 1):
                hit = False
                tt = np.inf
                if h < n:
                    tt = t[o[h]]
                    if tt < t0:
                        continue
                    if tt <= t1:
                        hit = e[o[h]] >= Kw[w]
                        if not hit:
                            continue
                    else:
                        tt = np.inf
                if open_t >= 0 and tt - last_w > pr[WHOLD]:    # watch closed (or end of record): play the ground sensor
                    t_out = min(last_w + pr[WHOLD], t1)
                    inst = open_t + q_dep[c]
                    w_n[c, w] += 1
                    w_t[c, w] += max(t_out - inst, 0.0)
                    if open_t < w_f[c, w]:
                        w_f[c, w] = open_t
                    if inst + 1.0 < t_out:
                        if len(v) == 0:
                            v = np.zeros(ng)
                            x = np.zeros(ng)
                            sr = np.array([key(kbase, i, g_tag)])
                            for j in range(ng):
                                z = gau(sr)
                                if j * step < P[7]:
                                    x[j] = disp(P, ep, pu, st, j * step) + z * gsig / np.sqrt(2.0)
                                if j >= day:
                                    v[j] = x[j] - x[j - day]
                        thr = Ks[0] * ref_v
                        j0 = int(np.ceil((inst + 1.0) / step - 1e-9))   # 24 h window starts after installation
                        for j in range(j0 + 1, ng):
                            ta = j * step + g_lat
                            if ta > t_out:
                                break
                            m2 = min(v[j], v[j - 1])
                            if m2 >= thr:
                                feed(ta, m2 / ref_v, Ks, onset, last, t1, ref, pr, o_n[cc], o_t[cc], o_l[cc], o_s[cc],
                                     o_f[cc])
                    open_t = -1.0
                if not hit:
                    break
                if open_t < 0:
                    open_t = tt
                    ref_v = max(bb[o[h]], 2.0 * gsig, 1e-9)
                last_w = tt
            finish(onset, last, t1, ref, pr, o_n[cc], o_t[cc], o_l[cc], o_s[cc], o_f[cc])


@njit(parallel=True, cache=True)
def run_block(idx, fail, kbase, pr, sens, s_sen, s_dt, s_off, s_geom, s_tag, c_st, c_lat, q_st, q_lat, q_dep, g_sen,
              g_lat, g_tag, Ks, Kw):
    n = len(idx)
    nt = c_st.shape[0] + q_st.shape[0] * len(Kw)
    nk = len(Ks)
    o_n = np.zeros((n, nt, nk), np.uint8)
    o_t = np.zeros((n, nt, nk), np.float32)
    o_l = np.zeros((n, nt, 2, nk), np.float32)
    o_s = np.zeros((n, nt, 2, nk), np.uint8)
    o_f = np.full((n, nt, nk), np.inf)
    w_n = np.zeros((n, q_st.shape[0], len(Kw)), np.uint8)
    w_t = np.zeros((n, q_st.shape[0], len(Kw)), np.float32)
    w_f = np.full((n, q_st.shape[0], len(Kw)), np.inf)
    par = np.zeros((n, 12))
    for a in prange(n):
        P, ep, pu, st = draw_slope(kbase, idx[a], fail, pr)
        par[a] = P
        run_slope(P, ep, pu, st, kbase, idx[a], pr, sens, s_sen, s_dt, s_off, s_geom, s_tag, c_st, c_lat, q_st, q_lat,
                  q_dep, g_sen, g_lat, g_tag, Ks, Kw, o_n[a], o_t[a], o_l[a], o_s[a], o_f[a], w_n[a], w_t[a], w_f[a])
    return o_n, o_t, o_l, o_s, o_f, w_n, w_t, w_f, par


# ---------------------------------------------------------------------------------------------- settings -> arrays
def compile_cfg(cfg, scenario, override=None):
    pr = dict(cfg["base"])
    pr.update(cfg["scenarios"][scenario])
    pr.update(override or {})
    pr["snow0"], pr["snow1"] = pr["snow_doy"]
    pr["mon0"], pr["mon1"] = pr["monsoon_doy"]
    vec = np.array([float(pr[k]) for k in PR])
    names = list(cfg["sensors"])
    sens = np.array([[float(cfg["sensors"][s].get(k, 0)) for k in SEN] for s in names])
    streams = {}

    def sid(s):
        k = "%s|%g|%d|%g" % (s["sensor"], s["revisit_d"], s["geom"], s["offset_d"])
        return streams.setdefault(k, (len(streams), s))[0]

    def table(cs):
        w = max(len(c["streams"]) for c in cs)
        ix, la = np.full((len(cs), w), -1, np.int64), np.zeros((len(cs), w))
        for i, c in enumerate(cs):
            for j, s in enumerate(c["streams"]):
                ix[i, j] = sid(s)
                la[i, j] = s.get("latency_d", cfg["sensors"][s["sensor"]]["latency_d"])
        return ix, la
    c_st, c_lat = table(cfg["configs"])
    q_st, q_lat = table(cfg["cue_configs"])
    st = [v[1] for v in streams.values()]
    g = cfg["sensors"]["ground"]
    return dict(pr=vec, sens=sens, s_sen=np.array([names.index(s["sensor"]) for s in st]),
                s_dt=np.array([float(s["revisit_d"]) for s in st]), s_off=np.array([float(s["offset_d"]) for s in st]),
                s_geom=np.array([s["geom"] for s in st]), s_tag=np.array([h64("stream", k) for k in streams], U),
                c_st=c_st, c_lat=c_lat, q_st=q_st, q_lat=q_lat,
                q_dep=np.array([float(c["deploy_d"]) for c in cfg["cue_configs"]]),
                g_sen=sens[names.index("ground")], g_lat=float(g["latency_d"]), g_tag=h64("stream", "ground_hourly"),
                Ks=np.array(cfg["K_grid"], float), Kw=np.array(cfg["Kw_grid"], float))


OUT = ["n", "ton", "lead", "on", "first", "wn", "wt", "wf", "par"]


def simulate(cfg, scenario, kind, idx, override=None):
    """Simulate slopes with the given numbers; returns a dict of per-slope arrays."""
    a = compile_cfg(cfg, scenario, override)
    kb = h64(cfg["seed"], scenario, kind)
    r = run_block(np.asarray(idx, np.int64), kind == "fail", kb, *[a[k] for k in (
        "pr", "sens", "s_sen", "s_dt", "s_off", "s_geom", "s_tag", "c_st", "c_lat", "q_st", "q_lat", "q_dep", "g_sen",
        "g_lat", "g_tag", "Ks", "Kw")])
    return dict(zip(OUT, r))


# ---------------------------------------------------------------------------------------------- settings file
def make_settings(prior_path, path):
    p = json.load(open(prior_path))
    b = p["base"]
    for k in ("use_alias_lower_bound", "refractory_d", "watch_memory_d"):
        b.pop(k)
    b.update({"v0_max": 50.0, "alias_mode": 0, "hold_d": 30.0, "persist_gap_d": 36.0, "watch_hold_d": 180.0,
              "bridge_d": 0.0, "max_span_pairs": 4, "sat_noise_mult": 1.0, "fail_episodes": 1,
              "pulse_rate_per_yr": 0.0, "pulse_R_median": 5.0, "pulse_R_sigma_ln": 1.0, "pulse_decay_d": 10.0,
              "pulse_bad_d": 12.0, "pulse_noise_mult": 2.0, "pulse_dropout": 0.5, "step_rate_per_yr": 0.0,
              "step_median_mm": 20.0, "step_sigma_ln": 1.0, "ice_fraction": 0.0, "ice_v0_median_mm_d": 50.0,
              "ice_v0_sigma_ln": 0.7, "ground_step_d": 1.0 / 24.0,
              "_sim2": "alias_mode 0 reject, 1 lower bound known, 2 wrong cycle; hold_d alarm stays on after last evidence;"
                       " persist_gap_d max gap between two confirming values; watch_hold_d watch and ground sensor kept"
                       " after last satellite exceedance (outlasts the snow season); bridge_d > 0 lets pairs span missing"
                       " acquisitions; fail_episodes failing slopes also have arrested episodes"})
    s = p["scenarios"]
    s.pop("phase_only")
    s.update({"alias_lower_bound": {"alias_mode": 1}, "alias_wrong_cycle": {"alias_mode": 2},
              "stress_creep": {"pulse_rate_per_yr": 2.0, "step_rate_per_yr": 0.1, "ice_fraction": 0.1},
              "_stress": "pulse, step and ice frequencies are invented; the true ones are unknown",
              "long_spans": {"bridge_d": 48.0, "max_span_pairs": 32},
              "sat_noise_x2": {"sat_noise_mult": 2.0}, "sat_noise_half": {"sat_noise_mult": 0.5},
              "fail_no_episodes": {"fail_episodes": 0}})
    s.pop("_stress")
    b["_stress"] = "stress_creep: pulse, step and ice frequencies are invented; the true ones are unknown"

    def S1(d, lat=2.0):
        o = {12: (0, 5), 6: (0, 2), 3: (0, 1), 1: (0, 0.5)}[d]
        return [{"sensor": "S1", "revisit_d": d, "geom": g, "offset_d": o[g], "latency_d": lat} for g in (0, 1)]

    def NI(d, lat):
        o = {12: (3, 9), 6: (0, 2), 3: (0, 1), 1: (0, 0.5)}[d]
        return [{"sensor": "NISAR", "revisit_d": d, "geom": g, "offset_d": o[g], "latency_d": lat} for g in (0, 1)]
    c = [{"name": "S1 %d d, delay 2 d" % d, "streams": S1(d)} for d in (12, 6, 3, 1)]
    c += [{"name": "S1 %d d, delay 1 d" % d, "streams": S1(d, 1.0)} for d in (12, 6)]
    c += [{"name": "NISAR %d d, delay %d d" % (d, l), "streams": NI(d, l)} for d in (12, 6, 3, 1) for l in (2, 5, 18)]
    c += [{"name": "S1 6 d + NISAR 12 d, NISAR delay %d d" % l, "streams": S1(6) + NI(12, l)} for l in (2, 5, 18)]
    c += [{"name": "Ground on every slope, daily",
           "streams": [{"sensor": "ground", "revisit_d": 1, "geom": 0, "offset_d": 0}]}]
    q = [{"name": "Two-tier: S1 6 d + NISAR 12 d (delay %d d), ground after %d d" % (l, d), "deploy_d": d,
          "streams": S1(6) + NI(12, l)} for l, d in ((5, 3), (5, 14), (5, 30), (2, 14), (18, 14))]
    q += [{"name": "Two-tier: S1 12 d, ground after 14 d", "deploy_d": 14, "streams": S1(12)},
          {"name": "Two-tier: S1 6 d, ground after 14 d", "deploy_d": 14, "streams": S1(6)}]
    out = {"_comment": "Settings for sim2.py. Built from prior.json; fixed before the run.", "seed": 20261223, "base": b,
           "scenarios": s, "sensors": p["sensors"], "configs": c, "cue_configs": q,
           "K_grid": [round(float(k), 3) for k in np.geomspace(1.05, 1500, 38)], "Kw_grid": [1.1, 1.5, 2, 3, 5, 8],
           "leads_d": [1, 3, 7, 14], "far_targets_per_slope_yr": [1.0, 0.1, 0.01], "bootstrap_reps": 400,
           "_evaluation": "K (and Kw) chosen on even-numbered slopes: false-alarm rate <= target, then highest mean of "
                          "P(warn >= 1, 3, 7, 14 d), ties to the lower K. One setting serves all four lead times. "
                          "Reported on odd-numbered slopes. 95 % intervals: slopes of both halves resampled, threshold "
                          "chosen again each time.",
           "_latency": "Sentinel-1: ESA states products within 24 h of observation; 1 d of processing assumed on top = 2 d."
                       " NISAR 5 d and 18 d measured on the August 2026 Langtang pairs, 2 d is prior.json's assumption."}
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    return sha(path)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------------------------------------- run
def run(a):
    cfg = json.load(open(a.settings))
    hs = sha(a.settings)
    names = list(cfg["scenarios"]) if a.scenarios == "all" else a.scenarios.split(",")
    t0 = time.time()
    for sc in names:
        d = os.path.join(a.out, sc)
        os.makedirs(d, exist_ok=True)
        meta = os.path.join(d, "meta.json")
        m = {"settings_sha256": hs, "sim2_sha256": sha(os.path.abspath(__file__)), "n": a.n, "chunk": a.chunk}
        if os.path.exists(meta):
            assert json.load(open(meta)) == m, "folder %s holds a different run" % d
        json.dump(m, open(meta, "w"))
        ts = time.time()
        for kind in ("fail", "creep"):
            for lo in range(0, a.n, a.chunk):
                f = os.path.join(d, "%s_%06d.npz" % (kind, lo))
                if os.path.exists(f):
                    continue
                if a.budget_s and time.time() - t0 > a.budget_s:
                    print("budget reached, stopping before", f, flush=True)
                    return
                r = simulate(cfg, sc, kind, np.arange(lo, min(lo + a.chunk, a.n)))
                r.pop("first"), r.pop("wf")
                r["ton"], r["lead"] = r["ton"].astype(np.float16), r["lead"].astype(np.float16)
                np.savez_compressed(f + ".part.npz", **r)
                os.replace(f + ".part.npz", f)
        print("[%7.1f s] %s done in %.1f s" % (time.time() - t0, sc, time.time() - ts), flush=True)


# ---------------------------------------------------------------------------------------------- merge and score
def load(d, kind):
    fs = sorted(f for f in os.listdir(d) if f.startswith(kind + "_") and f.endswith(".npz") and ".part" not in f)
    parts = [np.load(os.path.join(d, f)) for f in fs]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path + ".part", "w", newline="") as f:
        w = csv.DictWriter(f, keys, restval="")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("%.6g" % v if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
    os.replace(path + ".part", path)
    with open(path, newline="") as f:                          # read back: same rows, same text fields
        back = list(csv.DictReader(f))
    assert len(back) == len(rows) and all(str(b[k]) == str(r[k]) for b, r in zip(back, rows) for k in r
                                          if isinstance(r[k], str)), "CSV did not survive reading back"


def pick(far, pw, target):
    """far (..., k), pw (..., k) -> chosen index and validity; ties go to the first (lowest) threshold."""
    sc = np.where(far <= target, pw, -1.0)
    i = np.argmax(np.round(sc, 9), axis=-1)
    return i, np.take_along_axis(sc, i[..., None], -1)[..., 0] >= 0


def score(cfg, sc, d, log=print):
    leads, targets = cfg["leads_d"], cfg["far_targets_per_slope_yr"]
    F, C = load(d, "fail"), load(d, "creep")
    pr = dict(cfg["base"])
    pr.update(cfg["scenarios"][sc])
    yrs = (pr["t_end_d"] - pr["warmup_d"]) / YEAR
    n = min(len(F["n"]), len(C["n"]))
    A, Bh = np.arange(0, n, 2), np.arange(1, n, 2)
    Ks, Kw = np.array(cfg["K_grid"]), cfg["Kw_grid"]
    nc, nk, nw = len(cfg["configs"]), len(Ks), len(Kw)
    groups = [(c["name"], [i], None) for i, c in enumerate(cfg["configs"])]
    groups += [(c["name"], [nc + i * nw + w for w in range(nw)], i) for i, c in enumerate(cfg["cue_configs"])]
    rng = np.random.default_rng(int(h64(cfg["seed"], sc, "bootstrap") >> U(1)))
    R = cfg["bootstrap_reps"]

    def weights(m):
        return np.stack([np.bincount(rng.integers(0, m, m), minlength=m) for _ in range(R)]).astype(np.float32) / m
    WA, WB = [(weights(len(h)), weights(len(h))) for h in (A, Bh)]     # (failing, creeping) weights per half
    curves, summ = [], []
    ftime = F["par"][:, 7] - pr["warmup_d"]
    for name, cols, qi in groups:
        def flat(X):                                            # slopes x thresholds
            return X[:, cols].reshape(len(X), -1).astype(np.float32)
        nF = flat(C["n"]) / yrs
        lF, lC = [np.moveaxis(X["lead"][:, cols], 2, 0).reshape(2, len(X["n"]), -1).astype(np.float32) for X in (F, C)]
        oF, oC = [np.moveaxis(X["on"][:, cols], 2, 0).reshape(2, len(X["n"]), -1) for X in (F, C)]
        # metrics: arrays slopes x thresholds
        met_F = {"p_warn_%gd" % L: (lF[0] >= L) for L in leads}
        met_F.update({"chance_same_slope_%gd" % L: (lF[1] >= L) for L in leads})
        met_F.update({"p_on_%gd" % L: (oF[0] >> i & 1) for i, L in enumerate(leads)})
        met_F.update({"on_same_slope_%gd" % L: (oF[1] >> i & 1) for i, L in enumerate(leads)})
        met_F["frac_time_alarm_fail"] = flat(F["ton"]) / ftime[:, None]
        met_C = {"far_per_slope_yr": nF}
        met_C.update({"chance_creeper_%gd" % L: (lC[0] >= L) for L in leads})
        met_C.update({"on_creeper_%gd" % L: (oC[0] >> i & 1) for i, L in enumerate(leads)})
        met_C["frac_time_alarm_creep"] = flat(C["ton"]) / (yrs * YEAR)
        if qi is not None:
            rep = lambda X: np.repeat(X[:, qi].astype(np.float32), nk, axis=1)
            met_C["deployments_per_slope_yr"] = rep(C["wn"]) / yrs
            met_C["frac_time_ground_creep"] = rep(C["wt"]) / (yrs * YEAR)
        ptA = np.mean([met_F["p_warn_%gd" % L][A] for L in leads], axis=0, dtype=np.float32)
        full = {k: np.asarray(v[Bh], np.float32) for k, v in {**met_F, **met_C}.items()}
        est = {k: v.mean(0) for k, v in full.items()}
        boot = {k: (WB[0] if k in met_F else WB[1]) @ v for k, v in full.items()}
        farA, pA = nF[A].mean(0), ptA.mean(0)
        farAb, pAb = WA[1] @ nF[A], WA[0] @ ptA
        for j in range(len(farA)):
            curves.append({"scenario": sc, "config": name, "Kw": Kw[j // nk] if qi is not None else "", "K": Ks[j % nk],
                           "far_train": farA[j], **{k: v[j] for k, v in est.items()}})
        for tg in targets:
            i, ok = pick(farA, pA, tg)
            ib, okb = pick(farAb, pAb, tg)
            row = {"scenario": sc, "config": name, "far_target_per_slope_yr": tg,
                   "Kw": (Kw[i // nk] if qi is not None and ok else ""), "K": Ks[i % nk] if ok else "",
                   "reachable": int(ok), "far_train": farA[i] if ok else ""}
            ex = {}
            for k in est:
                e = est[k][i] if ok else 0.0
                bs = np.where(okb, boot[k][np.arange(R), ib], 0.0)
                row[k], row[k + "_lo"], row[k + "_hi"] = e, *np.percentile(bs, [2.5, 97.5])
                ex[k] = (e, bs)
            for L in leads:                                      # skill above chance, paired within the replicate
                a, b = ex["p_warn_%gd" % L], ex["chance_creeper_%gd" % L]
                row["excess_%gd" % L] = a[0] - b[0]
                row["excess_%gd_lo" % L], row["excess_%gd_hi" % L] = np.percentile(a[1] - b[1], [2.5, 97.5])
            le = lF[0][Bh][:, i]
            row["median_lead_d_if_warned_1d"] = float(np.median(le[le >= 1])) if ok and (le >= 1).any() else ""
            summ.append(row)
    log("%s scored: %d + %d slopes" % (sc, len(F["n"]), len(C["n"])))
    return curves, summ, n


def merge(a):
    cfg = json.load(open(a.settings))
    curves, summ, ns = [], [], {}
    for sc in cfg["scenarios"]:
        d = os.path.join(a.out, sc)
        if not os.path.exists(os.path.join(d, "meta.json")):
            continue
        m = json.load(open(os.path.join(d, "meta.json")))
        assert m["settings_sha256"] == sha(a.settings), sc
        c, s, n = score(cfg, sc, d)
        curves += c
        summ += s
        ns[sc] = n
    write_csv(os.path.join(a.out, "forecastsim_curves.csv"), curves)
    write_csv(os.path.join(a.out, "forecastsim_summary.csv"), summ)
    json.dump({"settings_sha256": sha(a.settings), "slopes_per_population": ns},
              open(os.path.join(a.out, "merge_info.json"), "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["settings", "run", "merge"])
    ap.add_argument("--prior", default=os.path.join(HERE, "prior.json"))
    ap.add_argument("--settings", default=os.path.join(HERE, "settings_sim2.json"))
    ap.add_argument("--out", default="out2")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--chunk", type=int, default=500)
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--budget-s", type=float, default=0)
    a = ap.parse_args()
    if a.cmd == "settings":
        print("settings sha256", make_settings(a.prior, a.settings))
    elif a.cmd == "run":
        run(a)
    else:
        merge(a)


if __name__ == "__main__":
    sys.path.insert(0, HERE)                                   # run as module `sim2`: numba's cache needs the real name
    import sim2
    sim2.main()
