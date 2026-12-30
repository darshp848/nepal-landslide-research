"""riverside: everything that decides a catch, a false alarm or a lost record is in this file."""
import json, os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_data as D, rs_rules as U
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
PREF = ['HHZ', 'BHZ', 'EHZ', 'SHZ', 'HNZ']
CAUTIOUS, SPEEDS, NEED = 20., (20., 10., 5.), 300      # m/s front speed for the pass mark; stated range; at least 5 min before the front is 10 km further down
T = pd.Timestamp
def days(a, b): return [str(x.date()) for x in pd.date_range(T(a).normalize(), T(b).normalize())]
def series(net, s, a, b):
    """glued days a..b as {band: log ratio to the usual level}, sharpness, first second"""
    dd = days(a, b); X, info = D.span(*net[s], s, dd, PREF); sig = [x[0] if x else None for x in info]; q = {k: U.ratio(X[k], U.usual(X[k], sig)) for k in 'LH'}
    return dict(q=q, S=X['S'], t0=T(dd[0]), info=info, days=dd)
def run60(q):
    z = np.where(np.isfinite(q), 10. ** (2 * np.nan_to_num(q)), 0.); c = np.concatenate([[0], np.cumsum(z)]); n = np.concatenate([[0], np.cumsum(np.isfinite(q))])
    r = np.zeros(len(q)); r[59:] = np.sqrt((c[60:] - c[:-60]) / np.maximum(n[60:] - n[:-60], 1)); return r
def flow_state(X, r):
    """state of the record, front time and last useful alarm second for one flow. Front at the station: observed where known, else the first time
    the one-minute loudness reaches half of its highest value in the window. Judged on 5-15 Hz whatever band the rule uses."""
    s = lambda t: int((T(t) - X['t0']).total_seconds()); a, b = s(r.window_start), s(r.window_end); q = X['q']['H']; ok = np.isfinite(q[a:b])
    o = dict(a=a, b=b, healthy_share=float(ok.mean())); w = run60(q)[a:b]; o['loudest_x_usual'] = float(w.max()) if ok.any() else np.nan
    tail = np.flatnonzero(ok); o['lost_at'] = a + int(tail[-1]) + 1 if len(tail) and tail[-1] < len(ok) - 600 else None      # record ends before the window does
    o['state'] = 'measured' if ok.mean() >= .8 or (o['lost_at'] and np.isfinite(q[a:o['lost_at']]).mean() >= .8 and o['lost_at'] - a > 600) else 'not measurable'
    if o['state'] != 'measured': return o
    if isinstance(r.front_at_station_observed, str) and r.front_at_station_observed: f = s(r.front_at_station_observed); o['front_source'] = 'observed'
    else: f = a + int(np.argmax(w >= .5 * w.max())); o['front_source'] = 'from the shaking'
    o['front'] = f; o['reach'] = {}
    for d in (5, 10, 20):
        for v in SPEEDS:
            if isinstance(r.downstream_arrival_observed, str) and r.downstream_arrival_observed and r.downstream_km == r.downstream_km:
                t1, x = s(r.downstream_arrival_observed), float(r.downstream_km); o['reach'][d, v] = t1 + (d - x) * 1000 / v if d >= x or isinstance(r.front_at_station_observed, str) is False else f + (t1 - f) * d / x
            else: o['reach'][d, v] = f + d * 1000 / v
    o['limit'] = o['reach'][10, CAUTIOUS] - NEED; o['visible'] = bool(w.max() >= 3); return o
def caught(alarms, o):
    x = [t for t in alarms if o['a'] <= t <= o['limit']]; return x[0] if x else None
def rule_alarms(X, rule, p):
    q = X['q'][p['band']]; return U.rule_a(q, p['k']) if rule == 'a' else U.rule_b(q, X['S'], p['k'], p['wait'], p['hold'], p['smax'])
def block(net, s, ref, last): return series(net, s, ref, last)
def scored_days(X, band):
    """per scored day (the first day is reference only): measurable hours in that band; a day counts when at least 20 h are measurable"""
    q = X['q'][band]; return [(d, float(np.isfinite(q[i * 86400:(i + 1) * 86400]).sum() / 3600)) for i, d in enumerate(X['days']) if i > 0]
def wilson(k, n):
    from scipy.stats import beta
    if n == 0: return (np.nan, np.nan)
    return (0. if k == 0 else beta.ppf(.025, k, n - k + 1), 1. if k == n else beta.ppf(.975, k + 1, n - k))
