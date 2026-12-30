"""The frozen rules. Times are minutes since 1970 (floats)."""
import numpy as np
SET = dict(n_missed=2, grace=10., vmin=3., vmax=15., radius_km=150., others_min=3, others_window=75.,
           rise_m=0.02, rise_lo=30., rise_hi=180., flood_rise=1.0, flood_back=72*60., silenced_min=360.,
           net_share=0.25, rain_mm=20., gust_kmh=60., frost_c=-2., alive=72*60.)
ROUND = np.array([5, 10, 15, 20, 30, 60, 120, 180, 240.])
WEEK = 7*1440.

def arrivals(rec, obs, stage):
    """one row per arrival (same minute = same packet): receipt time, newest reading time, its level"""
    ok = np.isfinite(rec) & np.isfinite(obs) & np.isfinite(stage) & (rec >= obs-5)
    rec, obs, stage = rec[ok], obs[ok], stage[ok]
    o = np.lexsort((obs, np.floor(rec))); rec, obs, stage = np.floor(rec[o]), obs[o], stage[o]
    last = np.r_[rec[1:] != rec[:-1], True] if len(rec) else np.zeros(0, bool)
    return rec[last], obs[last], stage[last]

def interval(rec):
    """expected interval per arrival, from that calendar week's median spacing"""
    I = np.full(len(rec), np.nan); prev = np.nan
    if len(rec) < 3: return I
    w = np.floor(rec/WEEK); g = np.diff(rec)
    for k in np.unique(w):
        m = w == k; gg = g[m[:-1]]
        if len(gg) >= 20: prev = ROUND[np.abs(ROUND-np.median(gg)).argmin()]
        I[m] = prev
    ok = np.isfinite(I)
    if ok.any(): I[~ok] = I[ok][0]
    return I

def silences(rec, obs, stage, runs):
    """list of silences inside unbroken runs of files [(start,end)]: last arrival, last reading, interval, alarm time, end (nan if open), index"""
    I = interval(rec); out = []
    for a, b in runs:
        ix = np.flatnonzero((rec >= a) & (rec < b))
        for j, i in enumerate(ix):
            nxt = rec[ix[j+1]] if j+1 < len(ix) else np.nan
            al = rec[i] + SET['n_missed']*I[i] + SET['grace']
            if not np.isfinite(al): continue
            if (np.isnan(nxt) and al < b) or nxt > al:
                out.append(dict(rec=rec[i], obs=obs[i], I=I[i], alarm=al, end=nxt, run_end=b, i=int(i), stage=float(stage[i])))
    return out

def fits(u, d, km):
    lo = d['obs'] - (u['rec'] + u['I']); hi = (d['rec'] + d['I']) - u['obs']
    return hi >= km*1000/SET['vmax']/60 and lo <= km*1000/SET['vmin']/60

def pair_rings(U, D, km):
    """rule b: one ring per overlapping pair of silences that fits"""
    out = []
    for u in U:
        for d in D:
            t = max(u['alarm'], d['alarm'])
            if t >= np.nanmin([u['end'], u['run_end']]) or t >= np.nanmin([d['end'], d['run_end']]): continue
            if fits(u, d, km): out.append(dict(alarm=t, u=u, d=d))
    return out

def rising(rec, obs, stage, i):
    dt = obs[i]-obs[:i]; ok = np.flatnonzero((dt >= SET['rise_lo']) & (dt <= SET['rise_hi']))
    if not len(ok): return False
    j = ok[np.abs(dt[ok]-60).argmin()]
    return stage[i]-stage[j] >= SET['rise_m']-1e-6

def rise72(obs, stage, i, start=-np.inf):
    m = (obs <= obs[i]) & (obs >= max(obs[i]-SET['flood_back'], start))
    return stage[i]-stage[m].min()

def merge(sil):
    """rule a on a river: overlapping silences are one ring"""
    out = []
    for s in sorted(sil, key=lambda s: s['alarm']):
        e = s['run_end'] if np.isnan(s['end']) else s['end']
        if out and s['alarm'] <= out[-1]['until']: out[-1]['until'] = max(out[-1]['until'], e); out[-1]['parts'].append(s)
        else: out.append(dict(alarm=s['alarm'], until=e, parts=[s]))
    return out

def exposure(recs, runs):
    """minutes with an arrival at every gauge in the last 72 h, inside runs"""
    tot = 0.
    for a, b in runs:
        t = np.arange(a, b, 60.); ok = np.ones(len(t), bool)
        for r in recs:
            r = r[(r >= a) & (r < b)]
            if not len(r): ok[:] = False; break
            k = np.searchsorted(r, t, side='right')-1
            ok &= (k >= 0) & (t-r[np.maximum(k, 0)] <= SET['alive'])
        tot += ok.sum()*60.
    return tot
