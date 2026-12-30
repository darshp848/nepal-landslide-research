"""EXPLORATORY, added after part B was scored: do these readers see the listed Himalayan collapses themselves?
33 case slopes and one like slope of each (random), six years of pictures with the case's collapse in a random column (2 to 5). d1_himalayatest.py ROOT draw|score"""
import sys, numpy as np, pandas as pd
R = sys.argv[1]
if sys.argv[2] == 'draw':
    rng = np.random.default_rng(20261228); k = pd.read_csv(R + '/key/partB_key.csv'); c = pd.read_csv(R + '/tables/partB_cases.csv').set_index('set'); o = []
    for s, u in k.groupby('set'):
        y = int(c.date[s][:4]); y0 = min(y - int(rng.integers(1, 5)), 2021)
        for q in (u[u.role == 'case'].iloc[0], u[u.role == 'like'].iloc[int(rng.integers(3))]):
            o.append(dict(set=s, role=q.role, name=q['name'], lon=q.lon, lat=q.lat, start=f'{y0}-01-01', cut=f'{y0 + 5}-12-31', event_year=y, codeB=q.code))
    o = pd.DataFrame(o).sample(frac=1, random_state=9); o.insert(0, 'code', [f'K{v}' for v in rng.choice(np.arange(1000, 10000), len(o), replace=False)]); o.to_csv(R + '/key/himalayatest_key.csv', index=False); print(len(o))
else:
    from statsmodels.stats.proportion import proportion_confint as ci
    k = pd.read_csv(R + '/key/himalayatest_key.csv'); c = pd.read_csv(R + '/tables/partB_cases.csv').set_index('set')
    r = [pd.read_csv(f'{R}/readings/K_r{i}.csv').set_index('code').reindex(k.code) for i in (1, 2)]; e = [pd.read_csv(f'{R}/readings/K_events_r{i}.csv') for i in (1, 2)]
    def joint(a, b, p, q):
        if a != 'cannot' and b != 'cannot': return 'event' if (p + q) / 2 >= 50 else 'none'
        if a != 'cannot' or b != 'cannot': return 'event' if (p if a != 'cannot' else q) >= 70 else 'cannot'
        return 'cannot'
    k['v1'], k['v2'] = r[0].verdict.values, r[1].verdict.values; k['joint'] = [joint(*z) for z in zip(k.v1, k.v2, r[0].p2km, r[1].p2km)]
    def dated(u, x):       # listed month is uncertain, so the column of the event year or the next one counts
        n = u.event_year - int(u.start[:4]) + 1; return any(int(w.last_without[1:]) <= n and n <= int(w.first_with[1:]) <= n + 1 for w in x[(x.code == u.code) & (x.p >= 50)].itertuples())
    k['year_ok'] = [(dated(u, e[0]) or dated(u, e[1])) for u in k.itertuples()]; k['large'] = k.set.map(c.large); k['nepal'] = k.set.map(c.nepal); k['why1'] = r[0].why.values; k['why2'] = r[1].why.values
    a, b = k[k.role == 'case'], k[k.role == 'like']; rows = []
    for nm, x, n in [('listed collapses seen (slope called event)', (a.joint == 'event').sum(), len(a)), ('... and in the right year', ((a.joint == 'event') & a.year_ok).sum(), len(a)), ('... large ones, right year', ((a.joint == 'event') & a.year_ok & a.large).sum(), a.large.sum()),
                     ('... Nepal, right year', ((a.joint == 'event') & a.year_ok & a.nepal).sum(), a.nepal.sum()), ('like slopes called event, of judged', (b.joint == 'event').sum(), (b.joint != 'cannot').sum()), ('case slopes not judged', (a.joint == 'cannot').sum(), len(a))]:
        lo, hi = ci(x, n, method='wilson'); rows.append(dict(measure=nm, count=int(x), of=int(n), share=round(x / n, 3), low95=round(lo, 3), high95=round(hi, 3)))
    t = pd.DataFrame(rows); t.to_csv(R + '/tables/himalayatest_score.csv', index=False); k.to_csv(R + '/tables/himalayatest_codes.csv', index=False); print(t.to_string(index=False)); print(a[['name', 'event_year', 'large', 'joint', 'year_ok', 'why1']].to_string())
