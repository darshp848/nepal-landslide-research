"""valleyhead: score the frozen rules. Everything that decides a catch, a false alarm or its cause is in this file."""
import json, os, numpy as np, pandas as pd, vh, rules
HERE = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(HERE + '/params.json')); FL = P['floor_log10_mps']
B1, B2 = P['noise_days_back'], P['noise_days_back_shifted']
def hav(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d)); h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2; return 12742 * np.arcsin(np.sqrt(h))
def noise_for(dc, n, s, d, cha, back=B1, block=3):
    """usual loudness for day d; days of a 3-day quiet block share the window that ends before the block"""
    for k in range(block):
        e = str((pd.Timestamp(d) - pd.Timedelta(days=k)).date())
        if sum(os.path.exists(f'{vh.W}{n}.{s}/{str((pd.Timestamp(e) - pd.Timedelta(days=b)).date())}_n.{cha}.npz') for b in back) >= 3: return vh.noise(dc, n, s, e, cha, back)
    return None
def station_day(dc, st, d, back=B1):
    """(status, day record, noise, r, rc). status: ok | missing | broken"""
    n, s = st.split('.'); o = vh.day(dc, n, s, d)
    if o is None: return 'missing', None, None, None, None
    N = noise_for(dc, n, s, d, str(o['cha']), back)
    if N is None: return 'missing', o, None, None, None
    m = np.nanmedian(o['A']) if np.isfinite(o['A']).any() else -99
    if N[0] < FL or m < FL: return 'broken', o, N, None, None      # quieter than the quietest place on Earth: a dead sensor
    r, rc = rules.prepare(o['A'], o['C'], N[0]); return 'ok', o, N, r, rc
def alarms(r, rc, S): return {'a': rules.rule_a(r, rc, S, P['a']), 'b': rules.rule_b(r, rc, S, P['b'])}
def caught(t, on):
    """first alarm from 10 min before the first shaking to 90 s after it -> delay in s, else None"""
    x = [int(v) for v in t if on - P['early_s'] <= v <= on + P['deadline_s']]; return (x[0] if x else None)
def score_case(dc, st, tcat, back=B1):
    d = str(tcat.date()); sec = int((tcat - pd.Timestamp(d)).total_seconds()); stt, o, N, r, rc = station_day(dc, st, d, back)
    if o is None: return dict(status='missing')
    if stt != 'ok': return dict(status=stt)
    if np.isfinite(o['A'][max(sec - 600, 0):sec + 180]).mean() < .8: return dict(status='gap')
    out = dict(status='ok', cha=str(o['cha']), noise_log10=N[0]); q = rules.onset(r, sec)
    if q is None: return dict(out, visible=False, a=False, b=False)
    on, pk, snr = q; al = alarms(r, rc, o['S']); w = r[on:on + 240]
    out.update(visible=True, onset_minus_listed_s=on - sec, loudest_ratio=float(r[pk]), rise_s=pk - on, pv_log10=float(np.log10(r[pk]) + N[0]), dur_s=int((w >= .2 * r[pk]).sum()), loud40_s=int((w >= 40).sum()))
    for k in 'ab':
        t = caught(al[k], on); late = [int(v) for v in al[k] if on + P['deadline_s'] < v <= on + 300]
        out[k] = t is not None; out[k + '_delay_s'] = None if t is None else t - on; out[k + '_late_s'] = late[0] - on if t is None and late else None
        out[k + '_alarms'] = [int(v) for v in al[k]]; out['onset'] = on
    e = rules.episodes(r, P['b']['k'], P['b']['D']); e = [v for v in e if on - 5 <= v <= on + 200]
    if e: out.update({'f_' + k: v for k, v in rules.feats(r, rc, o['S'], e[0], P['b']['k'], P['b']['D']).items()})
    return out
# ---- causes of false alarms ----
VOLC = {'AV.ILW', 'AV.IVE', 'AV.ILSW', 'AV.INE', 'AV.RDN', 'AV.RED', 'AV.REF', 'AV.SPCP', 'AV.SPBG', 'CC.SEP', 'UW.EDM', 'UW.RCS', 'UW.RCM', 'UW.STAR', 'UW.ASR', 'UW.MBW'}
class Quakes:
    """USGS ComCat lists: M1+ within 100 km, M3+ to 1000 km, M4.5+ worldwide"""
    def __init__(s, C):
        g = pd.read_pickle(C + 'eq_global45.pkl'); g['time'] = pd.to_datetime(g.time, utc=True, format='ISO8601').dt.tz_localize(None); s.g = g.sort_values('time').reset_index(drop=True)
        s.l = {k: d.sort_values('time').reset_index(drop=True) for k, d in pd.read_pickle(C + 'eq_local.pkl').groupby('sta')}
    def at(s, st, t):
        """listed earthquake whose waves fit alarm time t: (near | distant, magnitude, km)"""
        m = vh.meta(*st.split('.'))[-1]; la, lo = m['lat'], m['lon']; best = None
        if st in s.l:
            d = s.l[st]
            for r in d.iloc[d.time.searchsorted(t - pd.Timedelta('700s')):d.time.searchsorted(t)].itertuples():
                km = float(np.hypot(hav(la, lo, r.latitude, r.longitude), r.depth or 0)); dt = (t - r.time).total_seconds(); e = r.mag - 1.66 * np.log10(max(km, 5))
                if km / 8.5 <= dt <= km / 2.5 + 90 + (60 if r.mag >= 4 else 0) and e > -1.6 and (best is None or e > best[3]): best = ('near earthquake' if km <= 100 else 'distant earthquake', r.mag, round(km), e)
        if best is None:
            for r in s.g.iloc[s.g.time.searchsorted(t - pd.Timedelta('3600s')):s.g.time.searchsorted(t)].itertuples():
                km = float(hav(la, lo, r.latitude, r.longitude)); dt = (t - r.time).total_seconds(); e = r.mag - 1.66 * np.log10(max(km, 5))
                lo_, hi = (km / 8.5, km / 2.5 + 150) if km < 1000 else (min(km / 9.5, 1200) - 30, km / 3 + 300)
                if lo_ <= dt <= hi and r.mag >= (4.5 if km < 3000 else 5.5) and (best is None or e > best[3]): best = ('distant earthquake', r.mag, round(km), e)
        return best
def cause(Q, st, day, t, r, rc, S, other_days):
    """order fixed: listed earthquake; machine (same clock time within 2 min on a neighbouring day); weather or river (already 3x usual in the
    half hour before, or sustained high-pitched); volcanic tremor (volcano station, loud >= 10 min); else unknown (may be ice or rock falls)"""
    q = Q.at(st, pd.Timestamp(day) + pd.Timedelta(seconds=int(t)))
    if q: return q[0], f'M{q[1]:.1f} at {q[2]} km'
    if any(abs(x - t) <= 120 for x in other_days): return 'people and machines', 'same clock time on a neighbouring day'
    pre = r[max(t - 1900, 0):max(t - 130, 1)]; pre = pre[pre > 0]; f = rules.feats(r, rc, S, t, P['b']['k'], P['b']['D'])
    if len(pre) > 300 and np.median(pre) >= 3: return 'weather and rivers', 'already loud in the half hour before'
    if (r[t:t + 600] >= P['b']['k'] / 2).mean() > .9: return ('volcanic tremor', 'loud for over 10 min') if st in VOLC and f['ca'] < -.1 else ('weather and rivers', 'loud for over 10 min')
    return 'unknown', ''
def scan_days(Q, dc, st, days, back=B1):
    """alarms and record state for a list of days"""
    rec, out = [], []; keep = {}
    for d in days:
        s, o, N, r, rc = station_day(dc, st, d, back); rec.append(dict(station=st, day=d, state=s, hours=float(np.isfinite(o['A']).mean() * 24) if o is not None else 0., noise_log10=N[0] if N else np.nan))
        if s == 'ok': keep[d] = (alarms(r, rc, o['S']), r, rc, o['S'])
    for d, (al, r, rc, S) in keep.items():
        nb = [str((pd.Timestamp(d) + pd.Timedelta(days=k)).date()) for k in (-1, 1)]
        for k in 'ab':
            oth = [x for e in nb if e in keep for x in keep[e][0][k]]
            for t in al[k]: out.append(dict(station=st, day=d, rule=k, t=int(t), utc=str(pd.Timestamp(d) + pd.Timedelta(seconds=int(t))), **dict(zip(('cause', 'note'), cause(Q, st, d, int(t), r, rc, S, oth))), **{'f_' + a: b for a, b in rules.feats(r, rc, S, int(t), P['b']['k'], P['b']['D']).items()}))
    return rec, out
