"""riverside: applies the frozen rules (params.json, rs_rules, rs_score) to flows, quiet days and near earthquakes. Reporting only; decides nothing."""
import types, numpy as np, pandas as pd, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_score as SC, rs_rules as U
R = SC.HERE; P = json.load(open(R + 'params.json')); PAIRS = json.load(open(R + 'pairs.json')); RU = P['rules']; T = pd.Timestamp
def al(X, name): p = dict(RU[name]); return SC.rule_alarms(X, 'a' if name == 'a' or p.get('on') == 'a' else 'b', p)
def pair_al(X1, X2, km, name): return U.rule_c(al(X1, name), al(X2, name), km)
def lower_state(X2, r):
    if PAIRS[r.station][1] == r.station: return SC.flow_state(X2, r)
    q = types.SimpleNamespace(**r._asdict()); q.front_at_station_observed = None; q.downstream_arrival_observed = None; q.downstream_km = np.nan
    q.window_end = str(T(r.window_end) + pd.Timedelta(seconds=PAIRS[r.station][2] * 1000 / 3)); return SC.flow_state(X2, q)
def flow(net, r):
    a = T(r.window_start) - pd.Timedelta('1D'); X = SC.series(net, r.station, a, r.window_end); o = SC.flow_state(X, r); at = lambda s: str(X['t0'] + pd.Timedelta(seconds=int(s)))
    d = dict(id=r.id, channel=r.channel, part=r.part, evidence=r.evidence, station=r.station, record=o['state'], measurable_share=round(o['healthy_share'], 3), loudest_minute_x_usual=round(o['loudest_x_usual'], 1) if o['loudest_x_usual'] == o['loudest_x_usual'] else None,
             record_ends_in_window=at(o['lost_at']) if o['lost_at'] else '', instrument=(X['info'][-1] or ('',))[0])
    sil = gaps(X, P['silence_rule']['gap_s']); g = [t for t in sil if o['a'] <= t <= o['b']]; d['silence_alarm'] = at(g[0]) if g else ''
    if o['state'] == 'measured':
        d.update(visible=o['visible'], front_at_station=at(o['front']), front_source=o['front_source'])
        for n in ('a', 'b'):
            A = al(X, n); c = SC.caught(A, o); d['caught_' + n] = c is not None; d['alarm_' + n] = at(c) if c is not None else ''
            late = [t for t in A if o['limit'] < t <= o['b'] + 3600]; d['late_' + n] = at(late[0]) if c is None and late else ''
            d['ringing_before_' + n] = any(s < o['a'] <= e + U.REARM for s, e in U.episodes(U.hits(X['q'][RU[n]['band']], RU[n]['k'])))
            if n == P['main_rule']:
                for k in (5, 10, 20):
                    for v in SC.SPEEDS: d[f'gain_min_{k}km_{v:.0f}mps'] = round((o['reach'][k, v] - c) / 60, 1) if c is not None else None
    if r.station in PAIRS and r.station != 'WOW':
        u, l, km = PAIRS[r.station]; X1 = X if u == r.station else SC.series(net, u, a, r.window_end); e2 = r.window_end if l == r.station else str(T(r.window_end) + pd.Timedelta(seconds=km * 1000 / 3)); X2 = X if l == r.station else SC.series(net, l, a, e2)
        if l != r.station: X1 = SC.series(net, u, a, e2)
        o2 = lower_state(X2, r); up = np.isfinite(X1['q']['H'][o2['a']:o2['b']]).mean() >= .8; ok = o2['state'] == 'measured' and up; d['pair_record'] = 'measured' if ok else 'not measurable'
        for n in ('c_a', 'c_b'): d['caught_' + n] = SC.caught(pair_al(X1, X2, km, n), o2) is not None if ok else None
    else: d['pair_record'] = 'no pair'
    return d
def gaps(X, g):
    """start+g of every stretch without measurable shaking of at least g seconds (raw record, not the usual level)"""
    bad = ~np.isfinite(X['S']); z = np.flatnonzero(np.diff(np.concatenate([[0], bad.astype(int), [0]]))); return [int(s + g) for s, e in zip(z[::2], z[1::2]) if e - s >= g]
def quiet(net, r):
    X = SC.block(net, r.station, r.ref_day, r.last_scored); A = {n: al(X, n) for n in ('a', 'b')}; sd = SC.scored_days(X, 'H'); pr = None
    if r.station in PAIRS:
        u, l, km = PAIRS[r.station]
        try: X1 = X if u == r.station else SC.block(net, u, r.ref_day, r.last_scored); X2 = X if l == r.station else SC.block(net, l, r.ref_day, r.last_scored); pr = {n: pair_al(X1, X2, km, n) for n in ('c_a', 'c_b')}
        except IOError: pr = None
    sil = gaps(X, P['silence_rule']['gap_s']); days, alarms = [], []
    for i, (d, h) in enumerate(sd, 1):
        have = X['info'][i] is not None; st = 'measured' if h >= 20 else ('missing' if not have else 'not measurable'); e = dict(channel=r.channel, part=r.part, station=r.station, block=f'{"wet" if r.wet else "dry"}{r.order}', day=d, wet_season=bool(r.wet), state=st, measurable_hours=round(h, 2))
        for n in ('a', 'b'): e['alarms_' + n] = sum(t // 86400 == i for t in A[n]) if st == 'measured' else None
        if pr is not None:
            hr = float((np.isfinite(X1['q']['H'][i * 86400:(i + 1) * 86400]) & np.isfinite(X2['q']['H'][i * 86400:(i + 1) * 86400])).sum() / 3600); e['pair_hours'] = round(hr, 2)
            for n in ('c_a', 'c_b'): e['alarms_' + n] = sum(t // 86400 == i for t in pr[n]) if hr >= 20 else None
        e['silences_5min'] = sum(t // 86400 == i for t in sil); days.append(e)
        if st == 'measured':
            for n in ('a', 'b'):
                for t in A[n]:
                    if t // 86400 == i: q = X['q']['H'][t:t + 3600]; alarms.append(dict(channel=r.channel, part=r.part, station=r.station, wet_season=bool(r.wet), rule=n, utc=str(X['t0'] + pd.Timedelta(seconds=t)), loudest_x_usual_next_hour=round(float(10 ** np.nanmax(q)), 1), minutes_above_8x_next_hour=round(float((q > np.log10(8)).mean() * 60), 1), other_alarm_times=[(x // 86400, x % 86400) for x in A[n] if x // 86400 != i]))
    return days, alarms
def quake(net, r):
    t = T(r.time); X = SC.series(net, r.station, t - pd.Timedelta('1D'), t + pd.Timedelta('15min')); s = int((t - X['t0']).total_seconds()); ok = np.isfinite(X['q']['H'][s:s + 600]).mean() >= .8; d = dict(station=r.station, channel=r.channel, part=r.part, time=str(t), mag=r.mag, km=round(r.km, 1), record='measured' if ok else 'not measurable')
    for n in ('a', 'b'): d['rang_' + n] = any(s <= x <= s + 600 for x in al(X, n)) if ok else None
    if ok: d['loudest_x_usual'] = round(float(10 ** np.nanmax(X['q']['H'][s:s + 600])), 1)
    return d
