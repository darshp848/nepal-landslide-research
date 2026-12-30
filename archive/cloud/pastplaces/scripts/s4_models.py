# Step 4 (run only after the freeze): train on some regions, test on the one left out.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, json, hashlib, os
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from s3_cases_controls import SIMPLE, TERR, CLIM, SHAKE, REGS, STEEP, NEAR_ICE
F = './work/results/pastplaces/frozen/'; O = './work/results/pastplaces/tables/'; os.makedirs(O, exist_ok=True)

def check():
    h = json.load(open(F+'HASHES.json'))
    for k, v in h['sha256'].items():
        assert hashlib.sha256(open(F+k, 'rb').read()).hexdigest() == v, k
    return h['frozen_utc']

def model(kind):
    if kind == 'logistic': return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
    return RandomForestClassifier(500, min_samples_leaf=20, max_features='sqrt', n_jobs=2, random_state=0)

def wts(y, reg):  # every training region counts the same; cases and controls count the same
    w = np.zeros(len(y))
    for r in np.unique(reg):
        for c in (0, 1): m = (reg == r) & (y == c); w[m] = 1/max(m.sum(), 1)
    return w*len(y)/w.sum()

def fit(kind, X, y, reg):
    m = model(kind); w = wts(y, reg)
    return m.fit(X, y, logisticregression__sample_weight=w) if kind == 'logistic' else m.fit(X, y, sample_weight=w)

def auc(s1, s0):
    a = np.concatenate([s1, s0]); r = pd.Series(a).rank().values[:len(s1)]
    return (r.sum()-len(s1)*(len(s1)+1)/2)/(len(s1)*len(s0))

def capture(m, cols, C, B, tag=''):
    """Rank all steep ground of the unseen region on one map; how many collapses fall in the top 1 and 5 %?"""
    sb = m.predict_proba(B[cols].values)[:, 1]; mc = [c+'_map' if c in CLIM+SHAKE else c for c in cols]
    sc = m.predict_proba(C[mc].values)[:, 1]; ok = (C.slope >= STEEP) & ((C.dist_ice <= NEAR_ICE) if not tag.startswith('allsteep') else True)
    out = {}; km = lambda d: set(zip((d.x//1000).astype(int), (d.y//1000).astype(int))); a = B.cell_km2.iloc[0]
    for q in (1, 5):
        t = np.quantile(sb, 1-q/100); hit = (sc > t) & ok.values; w = B[sb > t]
        ks = km(C[hit]); empty = np.array([(i, j) not in ks for i, j in zip((w.x//1000).astype(int), (w.y//1000).astype(int))])
        out.update({f'cap{q}': hit.mean(), f'n_in{q}': int(hit.sum()), f'watched_km2_{q}': len(w)*a, f'empty_km2_{q}': empty.sum()*a})
    return out

SETS = dict(i=SIMPLE, ii=TERR, iii=TERR+CLIM)
def loro(C, K, B, sets=SETS, kinds=('logistic', 'forest'), regs=REGS, tests=None, tag='', boot=0, keep=None, seed=1):
    rows, D, coefs = [], [], []
    rng = np.random.default_rng(seed)
    A = pd.concat([C.assign(y=1), K.assign(y=0)], ignore_index=True); A = A[A.region.isin(list(regs)+list(tests or []))]
    for te in (tests or regs):
        tr = A[(A.region != te) & A.region.isin(regs)]; t = A[A.region == te]; b = B[B.region == te]; ct = C[C.region == te]
        for kd in kinds:
            sc = {}
            for n, cols in sets.items():
                m = fit(kd, tr[cols].values, tr.y.values, tr.region.values); s = m.predict_proba(t[cols].values)[:, 1]; sc[n] = s
                rows.append(dict(test=tag or 'main', unseen=te, kind=kd, model=n, n_cases=int(t.y.sum()), n_controls=int((t.y == 0).sum()), auc=auc(s[t.y == 1], s[t.y == 0]), **capture(m, cols, ct, b, tag)))
                if keep is not None: keep.append(t[['region', 'id', 'x', 'y', 'lon', 'lat', 'year']].assign(is_case=t.y, kind=kd, model=n, score=s))
                if kd == 'logistic': coefs.append(pd.DataFrame(dict(unseen=te, model=n, feature=cols, coef=m[-1].coef_[0])))
            if not boot: continue
            tb = t.block.values; ub = np.unique(tb); idx = {u: np.where(tb == u)[0] for u in ub}; y = t.y.values
            if kd == 'logistic':
                rb = tr.block.values; ur = {r: np.unique(rb[tr.region.values == r]) for r in tr.region.unique()}; ir = {u: np.where(rb == u)[0] for u in np.unique(rb)}
            n = boot if kd == 'logistic' else 2000
            for k in range(n):
                i = np.concatenate([idx[u] for u in rng.choice(ub, len(ub))]); yy = y[i]
                if yy.sum() < 3: continue
                if kd == 'logistic':   # re-draw the training regions as well
                    j = np.concatenate([ir[u] for r in ur for u in rng.choice(ur[r], len(ur[r]))]); q = tr.iloc[j]
                    s = {n_: fit(kd, q[c].values, q.y.values, q.region.values).predict_proba(t[c].values[i])[:, 1] for n_, c in sets.items()}
                else: s = {n_: v[i] for n_, v in sc.items()}
                D.append(dict(test=tag or 'main', unseen=te, kind=kd, rep=k, **{f'auc_{n_}': auc(v[yy == 1], v[yy == 0]) for n_, v in s.items()}))
    return pd.DataFrame(rows), pd.DataFrame(D), pd.concat(coefs) if coefs else None
