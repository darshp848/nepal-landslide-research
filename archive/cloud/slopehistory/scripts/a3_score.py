"""Part A scoring, by scoring_A.md. Usage: a3_score.py ROOT  (reads readings/A_r1.csv, A_r2.csv and key/partA_key.csv)"""
import sys, numpy as np, pandas as pd
from statsmodels.stats.proportion import proportion_confint as ci
R = sys.argv[1]
key = pd.read_csv(R + '/key/partA_key.csv')
r = [pd.read_csv(f'{R}/readings/A_r{i}.csv').set_index('code') for i in (1, 2)]
for x in r: assert set(x.index) == set(key.code) and x.index.is_unique and x.verdict.isin(['event', 'none', 'cannot']).all()

def joint(a, b, pa, pb):
    ja, jb = a != 'cannot', b != 'cannot'
    if ja and jb: return 'event' if (pa + pb) / 2 >= 50 else 'none'
    if ja or jb: return 'event' if (pa if ja else pb) >= 70 else 'cannot'
    return 'cannot'

for i in (0, 1):
    key[f'v{i+1}'] = r[i].verdict.reindex(key.code).values
    for c in ('p', 'dist_km', 'dir', 'size_km2', 'why'): key[f'{c}{i+1}'] = r[i][c].reindex(key.code).values
key['joint'] = [joint(k.v1, k.v2, k.p1, k.p2) for k in key.itertuples()]
key['gap_days'] = (pd.to_datetime(key['last']) - pd.to_datetime(key['first'])).dt.days
key['size'] = pd.cut(key.area_km2, [0, .25, .5, 99], right=False, labels=['0.1-0.25', '0.25-0.5', '0.5+'])
rows = []
def line(name, k, n, need=''):
    lo, hi = ci(k, n, method='wilson') if n else (np.nan, np.nan)
    rows.append(dict(measure=name, count=int(k), of=int(n), share=round(k / n, 3) if n else np.nan, low95=round(lo, 3), high95=round(hi, 3), mark=need))
ev, em = key[key.kind == 'event'], key[key.kind == 'empty']
for col, nm in (('joint', 'joint'), ('v1', 'reader 1'), ('v2', 'reader 2')):
    f = ev[col] == 'event'; jd = em[col] != 'cannot'; fa = em[col] == 'event'
    line(f'{nm}: events found, of all drawn', f.sum(), len(ev), 'pass >= 0.60, fail < 0.45' if col == 'joint' else '')
    b = ev.area_km2 >= .5; line(f'{nm}: events >= 0.5 km2 found', f[b].sum(), b.sum(), 'pass >= 0.70' if col == 'joint' else '')
    line(f'{nm}: false events, of judged empty intervals', fa.sum(), jd.sum(), 'pass <= 0.10, fail > 0.20' if col == 'joint' else '')
    line(f'{nm}: false events, of all empty intervals', fa.sum(), len(em))
    line(f'{nm}: events not judged', (ev[col] == 'cannot').sum(), len(ev)); line(f'{nm}: empty intervals not judged', (~jd).sum(), len(em))
    line(f'{nm}: events found, of those judged', f.sum(), (ev[col] != 'cannot').sum())
for s, g in ev.groupby('size', observed=False): line(f'joint: events found, {s} km2', (g.joint == 'event').sum(), len(g))
for t, g in ev.groupby(ev.gap_days > 60): line(f"joint: events found, gap {'over' if t else 'up to'} 60 days", (g.joint == 'event').sum(), len(g))
a, b = key.v1, key.v2; line('readers agree (event / none / cannot)', (a == b).sum(), len(key))
po = (a == b).mean(); pe = sum((a == v).mean() * (b == v).mean() for v in ('event', 'none', 'cannot'))
T = pd.DataFrame(rows); T.to_csv(R + '/tables/partA_score.csv', index=False); key.to_csv(R + '/tables/partA_codes.csv', index=False)
print(T.to_string(index=False)); print('kappa', round((po - pe) / (1 - pe), 2))
F, G, W = T.share[0], T.share[1], T.share[2]
print('PART A:', 'FAILS' if F < .45 or W > .20 else 'PASSES' if F >= .60 and G >= .70 and W <= .10 else 'BETWEEN (part B exploratory)')
fd = ev[ev.joint == 'event']; print('median reported distance of the top from the listed point, km:', fd[['dist_km1', 'dist_km2']].stack().median())
