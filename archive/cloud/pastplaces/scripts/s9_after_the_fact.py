# Step 9: looks taken AFTER the frozen results were seen. They explain; they decide no pass mark.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, s4_models as m
from sklearn.ensemble import RandomForestClassifier
from s3_cases_controls import SIMPLE, TERR, CLIM, REGS
C = pd.read_csv(m.F+'cases.csv'); C = C[C.region != 'HMA']; K = pd.read_csv(m.F+'controls.csv'); K = K[(K.set == 'main') & (K.region != 'HMA')]; B = pd.read_parquet(m.F+'background_ground.parquet'); B = B[B.set == 'main']
A = pd.concat([C.assign(y=1), K.assign(y=0)], ignore_index=True)
ICE = ['dist_ice', 'icefrac']; THIN = ['dh0010', 'dist_thin']; TEMP = ['pf_height', 'warm30', 'thaw_days', 'rain_thaw']
S = {'ii': TERR, '+ice nearness': TERR+ICE, '+thinning': TERR+THIN, '+temperature and rain': TERR+TEMP, 'iii': TERR+CLIM, 'iii without ice nearness': TERR+THIN+TEMP}
r, _, _ = m.loro(C, K, B, sets=S, tag='after the fact: which part'); r.to_csv(m.O+'after_which_part.csv', index=False, float_format='%.4g')
print(r.pivot_table(index=['kind', 'model'], columns='unseen', values='auc').assign(mean=lambda d: d.mean(axis=1)).round(3).to_string(), flush=True)
# is it climate, or just height above sea level, which the terrain model does not have?
h = []
for te in REGS:
    t = A[A.region == te]; q = A[A.region != te]; k = t.y.values == 1
    for kd in ('logistic', 'forest'):
        for n, cols in (('ii', TERR), ('ii + height above sea level', TERR+['elev']), ('ii + mean air temperature', TERR+['maat']), ('iii', TERR+CLIM), ('iii + height above sea level', TERR+CLIM+['elev'])):
            v = m.fit(kd, q[cols].values, q.y.values, q.region.values).predict_proba(t[cols].values)[:, 1]; h.append(dict(unseen=te, kind=kd, model=n, auc=m.auc(v[k], v[~k])))
h = pd.DataFrame(h); h.to_csv(m.O+'after_height_or_climate.csv', index=False, float_format='%.4g'); print(h.pivot_table(index=['kind', 'model'], columns='unseen', values='auc').assign(mean=lambda d: d.mean(axis=1)).round(3).to_string(), flush=True)
# trained and tested inside one region, five folds of 10 km blocks
o = []
for reg in REGS:
    a = A[A.region == reg].reset_index(drop=True); b = B[B.region == reg].reset_index(drop=True); bl = lambda d: np.floor(d.x/10000).astype(int).astype(str)+'_'+np.floor(d.y/10000).astype(int).astype(str)
    ub = np.unique(np.r_[bl(a).unique(), bl(b).unique()]); fold = dict(zip(ub, np.random.default_rng(1).permutation(len(ub)) % 5)); fa, fb = bl(a).map(fold).values, bl(b).map(fold).values
    for kd in ('logistic', 'forest'):
        for n, cols in m.SETS.items():
            sa, sb = np.zeros(len(a)), np.zeros(len(b)); sc = np.full(len(a), np.nan); mc = [c+'_map' if c in CLIM else c for c in cols]
            for f in range(5):
                q = a[fa != f]
                if not (fa == f).any(): continue
                md = m.fit(kd, q[cols].values, q.y.values, q.region.values); i = fa == f; sa[i] = md.predict_proba(a.loc[i, cols].values)[:, 1]; sb[fb == f] = md.predict_proba(b.loc[fb == f, cols].values)[:, 1]
                j = i & (a.y.values == 1)
                if j.any(): sc[j] = md.predict_proba(a.loc[j, mc].values)[:, 1]
            k = a.y.values == 1; ok = (a.slope >= 30) & (a.dist_ice <= 1000)
            o.append(dict(region=reg, kind=kd, model=n, auc=m.auc(sa[k], sa[~k]), cap5=((sc > np.quantile(sb, .95)) & ok)[k].mean(), cap1=((sc > np.quantile(sb, .99)) & ok)[k].mean()))
o = pd.DataFrame(o); o.to_csv(m.O+'after_inside_region.csv', index=False, float_format='%.4g'); print(o.round(3).to_string(), flush=True)
# forest again, redrawing the training regions as well (150 trees)
m.model = lambda kd: RandomForestClassifier(150, min_samples_leaf=20, max_features='sqrt', n_jobs=2, random_state=0)
rng = np.random.default_rng(4); D = []
ir = {u: np.where(A.block.values == u)[0] for u in A.block.unique()}
for k in range(100):
    d = {}
    for te in REGS:
        t = np.concatenate([ir[u] for u in rng.choice(A.block[A.region == te].unique(), A.block[A.region == te].nunique())]); y = A.y.values[t]
        q = A.iloc[np.concatenate([ir[u] for g in REGS if g != te for u in rng.choice(A.block[A.region == g].unique(), A.block[A.region == g].nunique())])]
        v = [m.auc(s[y == 1], s[y == 0]) for s in (m.fit('forest', q[c].values, q.y.values, q.region.values).predict_proba(A[c].values[t])[:, 1] for c in (TERR, TERR+CLIM))]; d[te] = v[1]-v[0]
    D.append(d)
D = pd.DataFrame(D); D['mean'] = D.mean(axis=1); q = D.quantile([.025, .5, .975]); q.to_csv(m.O+'after_forest_full_interval.csv', float_format='%.4g'); print(q.round(3).to_string(), (D['mean'] > 0).mean())
# watching: how much steep ground for one collapse a year?
A_ = pd.read_csv(m.O+'partA_scores.csv'); A_ = A_[A_.test == 'main']; yrs = dict(STE=36, GLBA=37, CHU=41); reg = __import__('json').load(open(m.F+'regions.json')); w = []
for g in REGS:
    n, a = reg[g]['cases'], reg[g]['watched_ground_km2']; x = A_[A_.unseen == g]; bst = x.loc[x.n_in5.idxmax()]; f = x[(x.kind == 'logistic') & (x.model == 'iii')].iloc[0]
    w.append(dict(region=g, collapses_per_year=n/yrs[g], searched_steep_km2=a, km2_for_one_a_year_unranked=a/(n/yrs[g]), best_model=f'{bst.kind} {bst.model}', best_caught=bst.n_in5, km2_for_one_a_year_best_model=bst.watched_km2_5/(bst.n_in5/yrs[g]), frozen_model_caught=f.n_in5, km2_for_one_a_year_frozen_model=f.watched_km2_5/(f.n_in5/yrs[g]) if f.n_in5 else np.nan))
w = pd.DataFrame(w)
for c in [c for c in w if c.startswith('km2_for')]: w[c.replace('km2_for', 'slopes_of_quarter_km2_for')] = w[c]*4
w.to_csv(m.O+'watching.csv', index=False, float_format='%.4g'); print(w.round(1).T.to_string())
