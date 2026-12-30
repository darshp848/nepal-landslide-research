"""Part B scoring by scoring_B.md. b3_score.py ROOT power | score"""
import sys, os, numpy as np, pandas as pd
from scipy.optimize import brentq
R = sys.argv[1]
def loglik(b, S):
    """S: list of (case exposed, exposed like slopes, judged like slopes); b may be an array"""
    c, k, m = np.array(S, float).T; b = np.atleast_1d(b)[:, None]
    l = (b * c - np.log(np.exp(b * c) + np.exp(b) * k + (m - k))).sum(1); return l if len(l) > 1 else l[0]
def fit(S):
    S = [s for s in S if 0 < s[0] + s[1] < 1 + s[2]]                     # sets that carry information
    if not S: return np.nan, np.nan, np.nan, 0
    g = np.linspace(-6, 6, 1201); l = loglik(g, S); i = l.argmax(); cut = l.max() - 1.9207
    f = lambda b: loglik(b, S) - cut
    lo = brentq(f, -6, g[i]) if l[0] < cut else -np.inf; hi = brentq(f, g[i], 6) if l[-1] < cut else np.inf
    b = -np.inf if i == 0 else np.inf if i == len(g) - 1 else g[i]
    return np.exp(b), np.exp(lo), np.exp(hi), len(S)

if sys.argv[2] == 'power':
    rng = np.random.default_rng(1); rows = []
    n = len(pd.read_csv(R + '/tables/partB_cases.csv'))
    for judged in (n, round(.8 * n)):
        for p0 in (.1, .2, .3, .5):
            for OR in (2, 3, 4, 5, 6, 8, 10):
                o = p0 / (1 - p0) * OR; p1 = o / (1 + o)
                w = np.mean([fit(list(zip(rng.random(judged) < p1, rng.binomial(3, p0, judged), [3] * judged)))[1] > 1 for _ in range(300)])
                rows.append(dict(sets=judged, like_slopes_with_history=p0, true_odds_ratio=OR, chance_lower_end_above_1=round(w, 2)))
    t = pd.DataFrame(rows); t.to_csv(R + '/tables/partB_power.csv', index=False)
    print(t.pivot_table(index=['sets', 'like_slopes_with_history'], columns='true_odds_ratio', values='chance_lower_end_above_1').to_string()); sys.exit()

key = pd.read_csv(R + '/key/partB_key.csv'); cs = pd.read_csv(R + '/tables/partB_cases.csv').set_index('set'); cov = pd.read_csv(R + '/key/partB_scenes.csv')
r = [pd.read_csv(f'{R}/readings/B_r{i}.csv').set_index('code') for i in (1, 2)]
for x in r: assert set(x.index) == set(key.code) and x.index.is_unique
def joint(a, b, pa, pb):
    ja, jb = a != 'cannot', b != 'cannot'
    if ja and jb: return 'event' if (pa + pb) / 2 >= 50 else 'none'
    if ja or jb: return 'event' if (pa if ja else pb) >= 70 else 'cannot'
    return 'cannot'
for i in (0, 1):
    q = r[i].reindex(key.code); key[f'v{i+1}'] = q.verdict.values; key[f'p2_{i+1}'] = q.p2km.values; key[f'p5_{i+1}'] = q.p500m.fillna(0).values
    key[f'bad{i+1}'] = q.bad_years.fillna('').str.split().str.len().values; key[f'why{i+1}'] = q.why.values
key['j2'] = [joint(k.v1, k.v2, k.p2_1, k.p2_2) for k in key.itertuples()]; key['j5'] = [joint(k.v1, k.v2, k.p5_1, k.p5_2) for k in key.itertuples()]
g = cov.groupby('code'); key['years'] = key.code.map(g.size()); key['readable'] = key.code.map(g.readable.sum())
key['debris'] = key.code.map(pd.read_csv(R + '/key/partB_debris.csv').set_index('code').debris_share)
def sets(col, use, cannot=None):
    S = []
    for s, u in key[key.set.isin(use)].groupby('set'):
        v = u[col] if cannot is None else u[col].replace('cannot', cannot)
        c = v[u.role == 'case'].iloc[0]; l = v[(u.role == 'like')]; l = l[l != 'cannot']
        if c != 'cannot' and len(l): S.append((int(c == 'event'), int((l == 'event').sum()), len(l)))
    return S
rows = []
def line(nm, S):
    o, lo, hi, inf = fit(S); a, k, m = (sum(x[i] for x in S) for i in range(3))
    rows.append(dict(result=nm, sets=len(S), cases_with_history=a, cases=len(S), like_with_history=k, like=m, share_cases=round(a / max(len(S), 1), 3), share_like=round(k / max(m, 1), 3), odds_ratio=round(o, 2), low95=round(lo, 2), high95=round(hi, 2), informative_sets=inf)); return o, lo, hi
al = list(cs.index); main = line('MAIN: within 2 km', sets('j2', al)); line('within 500 m', sets('j5', al))
line('largest cases only, 2 km', sets('j2', cs.index[cs.large])); d = key[key.role == 'case'].set_index('set').debris
line('without debris-covered ice, 2 km', sets('j2', d.index[~(d > .10)])); line('Nepal only, 2 km', sets('j2', cs.index[cs.nepal]))
line('reader 1 alone, 2 km', sets('v1', al)); line('reader 2 alone, 2 km', sets('v2', al))
line('cannot counted as history, 2 km', sets('j2', al, 'event')); line('cannot counted as none, 2 km', sets('j2', al, 'none'))
T = pd.DataFrame(rows); T.to_csv(R + '/tables/partB_result.csv', index=False); key.to_csv(R + '/tables/partB_slopes.csv', index=False); print(T.to_string(index=False))
o, lo, hi = main; print('MARK:', 'HELPS' if o >= 2 and lo > 1 else 'DOES NOT HELP' if o < 1.3 and hi < 2.5 else 'UNDECIDED')
a, b = key.v1, key.v2; po = (a == b).mean(); pe = sum((a == v).mean() * (b == v).mean() for v in ('event', 'none', 'cannot')); print('agreement', round(po, 3), 'kappa', round((po - pe) / (1 - pe), 2))
print(pd.crosstab(key.role, key.j2)); key['badshare'] = (key.bad1 + key.bad2) / 2 / key.years; key['progshare'] = key.readable / key.years
print(key.groupby('role')[['years', 'progshare', 'badshare', 'debris', 'scenes']].mean().round(3))
