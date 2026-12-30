"""Step 3: scores of the three frozen rules on the new cases. usage: 13_score.py cases_frozen.csv paths.csv rules.json first_run_dir outdir"""
import sys, json, numpy as np, pandas as pd
from scipy.stats import beta
CA, PA, RU, F, O = sys.argv[1:6]; R = json.load(open(RU)); B = 10000
D = pd.read_csv(CA).merge(pd.read_csv(PA), on='case_id', how='left')
V = D.volume_m3.copy(); t = V.isna() & (D.area_is == 'total'); V[t] = 10**((np.log10(D.area_m2[t])-1.9)/.57)
D['volume_used_m3'] = V; D['volume_guessed'] = D.volume_m3.isna()
def rules(D):
    D = D.copy(); X = dict(narrow=np.log10(D.width_m), size=np.log10(D.volume_used_m3), ice=D.ice_share, fall=D.fall_m/1000)
    D['s_N'] = -D.width_m; D['N'] = np.where(D.width_m.isna(), np.nan, D.width_m < R['N']['W_m'])
    for n in 'MB':
        r = R[n]; D['s_'+n] = r['intercept']+sum(c*(X[f]-m)/s for f, m, s, c in zip(r['features'], r['mean'], r['sd'], r['coef'])); D[n] = np.where(D['s_'+n].isna(), np.nan, D['s_'+n] > r['threshold'])
    return D
D = rules(D); D['eligible'] = D.outcome.isin(['yes', 'no']) & (D.reaches_river == True) & D.width_m.notna() & (D.volume_used_m3 >= .5e6)
D.to_csv(O+'/cases_scored.csv', index=False); E = D[D.eligible].copy(); E['y'] = E.outcome == 'yes'
print('not eligible:', D[~D.eligible][['case_id', 'name', 'reaches_river', 'width_m']].to_string())
cp = lambda k, n: (0. if k == 0 else beta.ppf(.025, k, n-k+1), 1. if k == n else beta.ppf(.975, k+1, n-k)) if n else (np.nan, np.nan)
def places(g, col): q = g.groupby('place')[col].agg(['sum', 'count']); return q['sum'].values.astype(float), q['count'].values.astype(float)
def score(E, name):
    out = []
    for n in 'NMB':
        L, S = E[E.y], E[~E.y]; o = dict(cases=name, rule=n, long=len(L), long_regions=L.region.nunique(), short=len(S), short_regions=S.region.nunique())
        if len(L): o.update(caught=int(L[n].sum()), catch=L[n].mean(), catch_exact_lo=cp(L[n].sum(), len(L))[0], catch_exact_hi=cp(L[n].sum(), len(L))[1])
        if len(S): o.update(false_calls=int(S[n].sum()), false=S[n].mean(), false_exact_lo=cp(S[n].sum(), len(S))[0], false_exact_hi=cp(S[n].sum(), len(S))[1])
        if len(L) and len(S):
            rng = np.random.default_rng(1); b = []
            for g in (L, S):
                k, m = places(g, n); i = rng.integers(0, len(k), (B, len(k))); b.append(k[i].sum(1)/m[i].sum(1))
            q = lambda x: np.quantile(x, [.025, .975])
            (o['catch_lo'], o['catch_hi']), (o['false_lo'], o['false_hi']) = q(b[0]), q(b[1]); o['gap'] = o['catch']-o['false']; o['gap_lo'], o['gap_hi'] = q(b[0]-b[1])
        out.append(o)
    return out
def pairs(l, s): d = l[:, None]-s[None]; return ((d > 0)+.5*(d == 0)).mean()
def within(E, name):
    out = []
    for n in 'NMB':
        G = [(r, g) for r, g in E.groupby('region') if g.y.any() and (~g.y).any()]
        if not G: out.append(dict(cases=name, rule=n, regions=0)); continue
        c = 's_'+n; W = np.array([g.y.sum()*(~g.y).sum()/(len(g)+1) for _, g in G]); v = np.array([pairs(g[g.y][c].values, g[~g.y][c].values) for _, g in G]); est = (W*v).sum()/W.sum()
        rng = np.random.default_rng(1); bs = np.zeros(B); pm = np.zeros(B)
        for w, (_, g) in zip(W/W.sum(), G):
            P = {k: [h[c].values for _, h in g[g.y == k].groupby('place')] for k in (True, False)}; a = g[c].values; k = int(g.y.sum())
            for j in range(B):
                l, s = (np.concatenate([P[u][i] for i in rng.integers(0, len(P[u]), len(P[u]))]) for u in (True, False)); bs[j] += w*pairs(l, s)
                z = rng.permutation(a); pm[j] += w*pairs(z[:k], z[k:])
        out.append(dict(cases=name, rule=n, regions=len(G), region_names='; '.join(f'{r} ({int(g.y.sum())} long, {int((~g.y).sum())} short, {x:.2f})' for (r, g), x in zip(G, v)), long_scores_higher=est, lo=np.quantile(bs, .025), hi=np.quantile(bs, .975), p_shuffle=((pm >= est-1e-12).sum()+1)/(B+1)))
    return out
V6 = E.volume_used_m3/1e6; sets = {'all new cases': E, 'size 0.5-2 million m3': E[V6 < 2], 'size 2-20 million m3': E[(V6 >= 2) & (V6 <= 20)], 'size over 20 million m3': E[V6 > 20], 'heights from before the event': E[E.dem_from_before == True], 'heights from after the event': E[E.dem_from_before != True],
  'without lake or dam starts': E[~E.start.isin(['lake wave', 'dam break'])], 'only source points of grade a': E[E.point_grade == 'a'], 'without dam points (grade b)': E[E.point_grade != 'b'], 'one case per place': E.sort_values('date').drop_duplicates('place'), 'river within 20 km': E[E.river_at_km <= 20], 'without borderline Ontake': E[E.borderline != 'yes'], 'without guessed sizes': E[~E.volume_guessed]}
S = pd.DataFrame([r for k, v in sets.items() for r in score(v, k)]); S.to_csv(O+'/scores_new.csv', index=False)
I = pd.DataFrame(within(E, 'all new cases')+within(sets['without borderline Ontake'], 'without borderline Ontake')); I.to_csv(O+'/within_region_new.csv', index=False)
n = S[(S.cases == 'all new cases') & (S.rule == 'N')].iloc[0]; gate = n.long >= 10 and n.long_regions >= 3 and n.short >= 30 and n.short_regions >= 3
G = dict(long=int(n.long), long_regions=int(n.long_regions), short=int(n.short), short_regions=int(n.short_regions), gate_met=bool(gate))
if gate:
    w = I.iloc[0]; hold = n.catch >= .75 and n.false <= .45 and n.gap_lo > 0 and w.long_scores_higher > .5; drop = n.gap_hi < .20 or w.hi < .5; G['verdict'] = 'holds' if hold else 'drop' if drop else 'undecided'
else: G['verdict'] = 'no verdict: too few new long flows, table only'
json.dump(G, open(O+'/gate.json', 'w'), indent=1); print(G)
A = pd.read_csv(F+'/cases.csv'); A = A[(A.reaches_river == True) & A.outcome.isin(['yes', 'no'])]; A = rules(A); A['y'] = A.outcome == 'yes'; sv = A['list'].isin(['StElias', 'Chugach', 'GlacierBay'])
k = ['case_id', 'name', 'region', 'place', 'y', 'N', 'M', 'B', 's_N', 's_M', 's_B']; P = {'POOLED: first run without the Alaskan surveys + new': pd.concat([A[~sv][k], E[k]]), 'POOLED: first run with the Alaskan surveys + new': pd.concat([A[k], E[k]]), 'first run alone, without the Alaskan surveys': A[~sv][k]}
for v in P.values(): v[['N', 'M', 'B']] = v[['N', 'M', 'B']].astype(float)
Q = pd.DataFrame([r for a, v in P.items() for r in score(v, a)]); Q2 = pd.DataFrame([r for a, v in P.items() for r in within(v, a)]); Q = Q.merge(Q2, on=['cases', 'rule']); Q['warning'] = 'contains the cases the lead came from; not a test'; Q.to_csv(O+'/pooled.csv', index=False)
H = pd.read_csv(F+'/tables/events_2026.csv'); H['volume_used_m3'] = H.volume_m3; H = rules(H)[['event', 'volume_m3', 'width_m', 'fall_m', 'ice_share', 'N', 'M', 's_M', 'B', 's_B', 'reported_outcome']]; H.to_csv(O+'/events_2026_last.csv', index=False)
pd.set_option('display.width', 250, 'display.max_columns', 40, 'display.max_colwidth', 90); print(S.round(3).to_string()); print(I.round(3).to_string()); print(Q.round(3).drop(columns='warning').to_string()); print(H.to_string())
