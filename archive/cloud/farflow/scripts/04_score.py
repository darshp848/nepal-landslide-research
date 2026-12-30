"""Gate, published thresholds, model against baselines on unseen regions, survey shares. Protocol: protocol.md.
usage: 04_score.py cases_frozen.csv paths.csv outdir"""
import sys, os, json, itertools, warnings
import numpy as np, pandas as pd
from scipy.stats import beta
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings('ignore')
C, P, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True); out = {}
D = pd.read_csv(C).merge(pd.read_csv(P), on='case_id', how='left')
def cp(k, n):
    return (0 if k == 0 else beta.ppf(.025, k, n-k+1), 1 if k == n else beta.ppf(.975, k+1, n-k)) if n else (np.nan, np.nan)
SURV = ['StElias', 'Chugach', 'GlacierBay']
# ---- inputs (A4, A5)
V = D.volume_m3.copy(); s = V.isna() & (D.area_is == 'source'); V[s] = 0.186*D.area_m2[s]**1.35
t = V.isna() & (D.area_is == 'total'); V[t] = 10**((np.log10(D.area_m2[t])-1.9)/0.57)
D['volume_used_m3'] = V; D['volume_guessed'] = D.volume_m3.isna()
D['size'] = np.log10(V); D['fall'] = D.fall_m/1000; D['angle'] = D.angle500; D['slope'] = D.slope5; D['narrow'] = np.log10(D.width_m); D['ice'] = D.ice_share
D['water'] = np.log10(D.water_km2); north = D.lat > 0; w = D.month.between(5, 10); D['season'] = np.where(north, w, ~w).astype(float)
# ---- gate
ok = D.reaches_river == True
E = D[ok & D.outcome.isin(['yes', 'no'])].copy()
def gate(X, col='outcome'):
    y = X[X[col] == 'yes']; n = X[X[col] == 'no']
    return dict(long=len(y), long_places=y.place.nunique(), long_regions=y.region.nunique(), short=len(n), short_not_survey=int((~n['list'].isin(SURV)).sum()), short_regions=n.region.nunique())
G = {'main, any distance': gate(E), 'river within 20 km': gate(E[E.river_at_km <= 20]), 'river within 10 km': gate(E[E.river_at_km <= 10]), 'without the 2 weak long cases': gate(E[~E.case_id.isin(['L07', 'L09'])]),
     'heights from before the event only': gate(E[E.dem_from_before == True]), 'wide count (late dam breaks too)': gate(D[ok & D.outcome_wide.isin(['yes', 'no'])], 'outcome_wide')}
G = pd.DataFrame(G).T; G['passes_15_from_4_and_25'] = (G.long >= 15) & (G.long_regions >= 4) & (G.short >= 25); G.to_csv(O+'/gate.csv'); print(G.to_string())
D['eligible'] = ok.where(D.outcome.isin(['yes', 'no']) | (D.outcome_wide == 'yes'))
D.drop(columns=[c for c in ('angle', 'slope', 'ice', 'fall') if c in D]).to_csv(O+'/cases_with_measures.csv', index=False)
E['y'] = (E.outcome == 'yes').astype(int); E = E.reset_index(drop=True)
print('not eligible:', D[~ok & (D.outcome == 'yes')].case_id.tolist(), 'short', int((~ok & (D.outcome == 'no')).sum()))
print('missing inputs', E[['size', 'fall', 'angle', 'slope', 'narrow', 'ice', 'water', 'season']].isna().sum().to_dict())
for c in ('slope', 'angle', 'narrow'): E[c] = E[c].fillna(E[c].median())

# ---- published thresholds as they stand
def thr(X, ang='angle500'):
    a, g = X[ang], X.slope5; fl = (a < 60) & (g > 10); dam = (a > 60) & (g < 10)
    r = {}
    for nm, call in (('both say flow (angle <60 and slope >10)', fl), ('not a clear dam (all but angle >60 and slope <10)', ~dam), ('angle <60 alone', a < 60), ('slope >10 alone', g > 10)):
        k = int((call & (X.y == 1)).sum()); n = int((X.y == 1).sum()); f = int((call & (X.y == 0)).sum()); m = int((X.y == 0).sum()); c = cp(k, n); d = cp(f, m)
        r[nm] = dict(caught=k, long=n, catch=k/n, catch_lo=c[0], catch_hi=c[1], short_called_long=f, short=m, false_alarm=f/m, fa_lo=d[0], fa_hi=d[1])
    return pd.DataFrame(r).T
TT = pd.concat({'all cases, angle over 500 m': thr(E), 'all cases, angle over 1000 m': thr(E, 'angle1000'), 'without Alaskan surveys, 500 m': thr(E[~E['list'].isin(SURV)]), 'without Alaskan surveys, 1000 m': thr(E[~E['list'].isin(SURV)], 'angle1000')})
TT.to_csv(O+'/published_thresholds.csv'); print(TT.astype(float).round(2).to_string())

# ---- model
CAND = ['angle', 'slope', 'narrow', 'ice', 'water', 'season', 'size', 'fall']
def fit(X, f):
    sc = StandardScaler().fit(X[f]); m = LogisticRegression(C=1.0, class_weight='balanced', max_iter=500).fit(sc.transform(X[f]), X.y); return lambda Z: m.decision_function(sc.transform(Z[f])), m.coef_[0]
def bll(y, z):
    p = np.clip(1/(1+np.exp(-z)), 1e-6, 1-1e-6); l = -(y*np.log(p)+(1-y)*np.log(1-p)); return np.mean([l[y == v].mean() for v in (0, 1) if (y == v).any()])
def inner(X, f):
    z = np.full(len(X), np.nan)
    for r in X.region.unique():
        tr = (X.region != r).values
        if X.y[tr].nunique() < 2: continue
        z[~tr] = fit(X[tr], f)[0](X[~tr])
    k = ~np.isnan(z); return bll(X.y.values[k], z[k])
def choose(X):
    f = []; best = np.log(2)
    while len(f) < 4:
        s_ = {c: inner(X, f+[c]) for c in CAND if c not in f}; c = min(s_, key=s_.get)
        if s_[c] >= best: break
        best = s_[c]; f.append(c)
    return f or ['size']
def rank(tr, z):      # share of training short cases below the score, ties halved
    tr = np.sort(tr); return (np.searchsorted(tr, z, 'left')+np.searchsorted(tr, z, 'right'))/2/len(tr)
def oof(X):
    R = {k: np.full(len(X), np.nan) for k in ('model', 'base1', 'base2')}; used = {}
    for r in X.region.unique():
        te = (X.region == r).values; tr = X[~te]
        if tr.y.nunique() < 2: continue
        f = choose(tr); used[r] = f; sh = (tr.y == 0).values
        for nm, ff in (('model', f), ('base1', ['size', 'fall'])):
            g, co = fit(tr, ff); R[nm][te] = rank(g(tr)[sh], g(X[te]))
            if nm == 'model': used[r] = dict(zip(f, co.round(2)))
        rate = tr.groupby('list').y.mean(); q = tr['list'].map(rate).values; z = X[te]['list'].map(rate).fillna(tr.y.mean()).values; R['base2'][te] = rank(q[sh], z)
    return R, used
def catch_at(y, s, fa=.40, w=None):
    """share of long cases caught when exactly fa of the short ones are called long; ties shared evenly"""
    w = np.ones(len(y)) if w is None else w; o = 0.; k = 0.; N = w[y == 0].sum()*fa; M = w[y == 1].sum()
    for v in np.unique(s)[::-1]:
        q = s == v; n = w[q & (y == 0)].sum(); m = w[q & (y == 1)].sum()
        if o+n >= N:
            k += m*((N-o)/n if n > 0 else 1); return k/M
        o += n; k += m
    return k/M
def judge(X, name, B=4000, seed=1):
    y = X.y.values; R, used = oof(X); S = {}; rng = np.random.default_rng(seed)
    for k, s_ in R.items():
        call = s_ > .60; S[k] = dict(catch_at_40=catch_at(y, s_), catch_train_thr=call[y == 1].mean(), fa_train_thr=call[y == 0].mean(), auc=np.mean([(a > b)+.5*(a == b) for a in s_[y == 1] for b in [s_[y == 0]]]))
    pl = X.place.values; Lp = np.unique(pl[y == 1]); Sp = np.unique(pl[y == 0]); regs = X.region.unique(); ix = {(p, v): np.where((pl == p) & (y == v))[0] for v, q in ((1, Lp), (0, Sp)) for p in q}
    g = []; gr = []; one = {k: [] for k in R}
    for b in range(B):
        i = np.concatenate([ix[p, 1] for p in rng.choice(Lp, len(Lp))]+[ix[p, 0] for p in rng.choice(Sp, len(Sp))]); c = {k: catch_at(y[i], R[k][i]) for k in R}
        g.append((c['model']-c['base1'], c['model']-c['base2'])); [one[k].append(c[k]) for k in R]
        if b < 2000:
            q = np.concatenate([np.where(X.region.values == r)[0] for r in rng.choice(regs, len(regs))])
            if 0 < y[q].sum() < len(q): c = {k: catch_at(y[q], R[k][q]) for k in R}; gr.append((c['model']-c['base1'], c['model']-c['base2']))
    g = np.array(g); gr = np.array(gr); ci = np.percentile(g, [2.5, 97.5], axis=0); cr = np.percentile(gr, [2.5, 97.5], axis=0)
    rows = [dict(run=name, what=k, **v, catch_lo=np.percentile(one[k], 2.5), catch_hi=np.percentile(one[k], 97.5)) for k, v in S.items()]
    gains = [dict(run=name, against=b, gain=S['model']['catch_at_40']-S[b]['catch_at_40'], lo=ci[0, j], hi=ci[1, j], lo_regions=cr[0, j], hi_regions=cr[1, j]) for j, b in enumerate(('base1', 'base2'))]
    m = S['model']; bb = max(('base1', 'base2'), key=lambda b: S[b]['catch_at_40']); gb = gains[('base1', 'base2').index(bb)]
    useful = m['catch_at_40'] >= .85 and m['catch_train_thr'] >= .85 and m['fa_train_thr'] <= .40 and all(q['lo'] > 0 for q in gains)
    verdict = 'useful' if useful else 'drop' if gb['hi'] < .10 else 'undecided'
    return rows, gains, dict(run=name, long=int(y.sum()), short=int((y == 0).sum()), better_baseline=bb, verdict=verdict, passes_on_catch=bool(m['catch_at_40'] >= .85)), used, R
RUNS = {'main': E, 'without Alaskan surveys': E[~E['list'].isin(SURV)], 'without 2 weak long cases': E[~E.case_id.isin(['L07', 'L09'])], 'river within 20 km': E[E.river_at_km <= 20]}
main_ok = bool(G.loc['main, any distance', 'passes_15_from_4_and_25']); print('GATE', main_ok)
if main_ok:
    A, B_, Vd, US = [], [], [], {}
    for k, X in RUNS.items():
        r, g, v, u, R = judge(X.reset_index(drop=True), k); A += r; B_ += g; v['gate_ok'] = bool((X.y.sum() >= 15) and X[X.y == 1].region.nunique() >= 4 and (X.y == 0).sum() >= 25); Vd.append(v); US[k] = u
        if k == 'main':
            Q = E[['case_id', 'name', 'region', 'list', 'outcome']].copy()
            for q in R: Q['rank_'+q] = R[q]
            Q.to_csv(O+'/scores_unseen_region.csv', index=False)
    A = pd.DataFrame(A); B_ = pd.DataFrame(B_); Vd = pd.DataFrame(Vd); A.to_csv(O+'/model_scores.csv', index=False); B_.to_csv(O+'/model_gains.csv', index=False); Vd.to_csv(O+'/verdicts.csv', index=False)
    json.dump(US, open(O+'/measures_chosen.json', 'w'), indent=1, default=float)
    print(A.round(3).to_string()); print(B_.round(3).to_string()); print(Vd.to_string()); print(json.dumps(US['main'], default=float))
    f = choose(E); g, co = fit(E, f); sh = np.sort(g(E)[E.y == 0]); json.dump(dict(features=f, coef=co.tolist()), open(O+'/final_model.json', 'w')); print('all-region model', f, co.round(2))
# ---- shares from complete surveys
Sv = D[D['list'].isin(SURV) & D.outcome.isin(['yes', 'no'])].copy(); us = D[(D['list'] == 'USGS-seismic') & (D.case_id == 'L15')]
R = []
def share(X, a, b):
    k = int((X.outcome == 'yes').sum()); n = len(X); lo, hi = cp(k, n); R.append(dict(group=a, kind=b, long=k, collapses=n, share=k/n if n else np.nan, lo=lo, hi=hi))
Q = Sv[Sv.reaches_river == True]; share(Q, 'all', 'path reaches a river'); share(Q[Q.river_at_km <= 10], 'all', 'river within 10 km'); share(Q[Q.river_at_km <= 20], 'all', 'river within 20 km')
for a, b, n in ((1e5, 5e5, '0.1-0.5 km2'), (5e5, 2e6, '0.5-2 km2'), (2e6, 1e9, 'over 2 km2')): share(Q[(Q.area_m2 >= a) & (Q.area_m2 < b)], 'size', n)
share(Q[Q.entry_on_ice == True], 'path', 'enters the valley on a glacier'); share(Q[Q.entry_on_ice != True], 'path', 'enters an ice-free valley')
for a, b in (('StElias',) * 2, ('Chugach',) * 2, ('GlacierBay',) * 2): share(Q[Q['list'] == a], 'survey', a)
R = pd.DataFrame(R); R.to_csv(O+'/survey_shares.csv', index=False); print(R.round(3).to_string()); print('survey cases', len(Sv), 'reach river', len(Q))
