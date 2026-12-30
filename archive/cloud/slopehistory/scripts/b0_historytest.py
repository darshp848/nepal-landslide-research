"""Extra test of the history layout, added before any Himalayan picture was seen: 16 Chugach events not drawn in part A and 16 empty slopes, 12 years each.
b0_historytest.py ROOT cases.csv draw | score"""
import sys, numpy as np, pandas as pd
R = sys.argv[1]; D = lambda a, lo, la: 111.195 * np.hypot((a.lon - lo) * np.cos(np.radians(la)), a.lat - la)
c = pd.read_csv(sys.argv[2]); c = c[c.region == 'CHU'].reset_index(drop=True); c['y'] = c['last'].str[:4].astype(int); c['y0'] = c['first'].str[:4].astype(int)
if sys.argv[3] == 'draw':
    rng = np.random.default_rng(20261227); A = pd.read_csv(R + '/key/partA_key.csv'); o = []
    for i in rng.permutation(len(c)):
        k = c.loc[i]
        if k.id in set(A.pair) or any(np.hypot((k.lon - q['lon']) * 53.3, (k.lat - q['lat']) * 111.2) < 1 for q in o): continue
        s = k.y - int(rng.integers(3, 11)); s = min(max(s, 1986), 2014)
        if not (s + 1 <= k.y0 and k.y <= s + 11): continue
        o.append(dict(kind='event', lon=k.lon, lat=k.lat, start=f'{s}-01-01', cut=f'{s + 11}-12-31', event_year=k.y, area_km2=k.area_km2))
        if len(o) == 16: break
    e = A[A.kind == 'empty'].reset_index(drop=True); n = 0
    for i in rng.permutation(len(e)):
        k = e.loc[i]; near = c[D(c, k.lon, k.lat) < 3]
        ok = [s for s in range(1986, 2015) if not ((near.y >= s) & (near.y0 <= s + 11)).any()]
        if not ok: continue
        s = int(rng.choice(ok)); o.append(dict(kind='empty', lon=k.lon, lat=k.lat, start=f'{s}-01-01', cut=f'{s + 11}-12-31')); n += 1
        if n == 16: break
    o = pd.DataFrame(o).sample(frac=1, random_state=5); o.insert(0, 'code', [f'T{v}' for v in rng.choice(np.arange(100, 1000), len(o), replace=False)])
    o.to_csv(R + '/key/historytest_key.csv', index=False); print(len(o), 'slopes drawn')
else:
    from statsmodels.stats.proportion import proportion_confint as ci
    k = pd.read_csv(R + '/key/historytest_key.csv'); r = [pd.read_csv(f'{R}/readings/T_r{i}.csv').set_index('code').reindex(k.code) for i in (1, 2)]
    ev = [pd.read_csv(f'{R}/readings/T_events_r{i}.csv') for i in (1, 2)]
    def joint(a, b, p, q):
        if a != 'cannot' and b != 'cannot': return 'event' if (p + q) / 2 >= 50 else 'none'
        if a != 'cannot' or b != 'cannot': return 'event' if (p if a != 'cannot' else q) >= 70 else 'cannot'
        return 'cannot'
    k['v1'], k['v2'] = r[0].verdict.values, r[1].verdict.values; k['joint'] = [joint(*z) for z in zip(k.v1, k.v2, r[0].p2km, r[1].p2km)]
    def dated(u):
        if u.kind != 'event': return ''
        n = u.event_year - int(u.start[:4]) + 1
        return any(any(int(w.last_without[1:]) <= n <= int(w.first_with[1:]) for w in x[(x.code == u.code) & (x.p >= 50)].itertuples()) for x in ev)
    k['right_year'] = [dated(u) for u in k.itertuples()]; rows = []
    for nm, a, n in [('events found (slope called event)', ((k.kind == 'event') & (k.joint == 'event')).sum(), 16), ('events found with the right year by at least one reader', (k.right_year == True).sum(), 16),
                     ('false calls, of judged empty slopes', ((k.kind == 'empty') & (k.joint == 'event')).sum(), ((k.kind == 'empty') & (k.joint != 'cannot')).sum()), ('readers agree', (k.v1 == k.v2).sum(), len(k))]:
        lo, hi = ci(a, n, method='wilson'); rows.append(dict(measure=nm, count=int(a), of=int(n), share=round(a / n, 3), low95=round(lo, 3), high95=round(hi, 3)))
    t = pd.DataFrame(rows); t.to_csv(R + '/tables/historytest_score.csv', index=False); k.to_csv(R + '/tables/historytest_codes.csv', index=False); print(t.to_string(index=False)); print(k[k.kind == 'event'][['area_km2', 'joint', 'right_year', 'event_year']].to_string())
