# Step 7: run Part A exactly as frozen. Checks the hashes first.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, json, time
import s4_models as m
from s3_cases_controls import SIMPLE, TERR, CLIM, SHAKE, REGS
t0 = time.time(); print('hashes match; frozen at', m.check())
C = pd.read_csv(m.F+'cases.csv'); K = pd.read_csv(m.F+'controls.csv'); B = pd.read_parquet(m.F+'background_ground.parquet')
Km, Bm = K[K.set == 'main'], B[B.set == 'main']; keep = []
A, D, W = m.loro(C, Km, Bm, boot=500, keep=keep); print('main', round(time.time()-t0), flush=True)
rows = [A]; draws = [D]
a, d, w4 = m.loro(C, Km, Bm, tests=['HMA'], tag='far check', boot=300, keep=keep); rows.append(a); draws.append(d); print('far', round(time.time()-t0), flush=True)
Ks, Bs = K[(K.set == 'allsteep')], B[B.set == 'allsteep']
a, d, _ = m.loro(C, Ks, Bs, tag='allsteep', boot=200); rows.append(a); draws.append(d); print('allsteep', round(time.time()-t0), flush=True)
strict = dict(i=SIMPLE, ii=TERR, iii=TERR+[c for c in CLIM if c != 'dist_thin'])
a, d, _ = m.loro(C[C.year >= 2015], Km[Km.year >= 2015], Bm, sets=strict, tag='strict 2015 on', boot=200); rows.append(a); draws.append(d); print('strict', round(time.time()-t0), flush=True)
a, d, _ = m.loro(C, Km, Bm, sets=dict(ii=TERR+SHAKE, iii=TERR+CLIM+SHAKE), tag='shaking added', boot=100); rows.append(a); draws.append(d)
u = []
for r, q in C[C.region != 'HMA'].sort_values('last').groupby('region'):
    s = []
    for i, e in q.iterrows():
        if all(np.hypot(e.x-f.x, e.y-f.y) > 500 for f in s): s.append(e); u.append(i)
Cu = C.loc[u]; print('places after merging repeats within 500 m', Cu.region.value_counts().to_dict())
a, d, _ = m.loro(Cu, Km[Km.matched_case.isin(Cu.id)], Bm, tag='repeats once', boot=100); rows.append(a); draws.append(d); print('all', round(time.time()-t0), flush=True)
A = pd.concat(rows); D = pd.concat(draws)
A.to_csv(m.O+'partA_scores.csv', index=False, float_format='%.5g'); D.to_parquet(m.O+'partA_redraws.parquet', index=False); W.to_csv(m.O+'partA_logistic_weights.csv', index=False, float_format='%.4g')
pd.concat(keep).to_parquet(m.O+'partA_point_scores.parquet', index=False)
# difference iii - ii
G = []
for (t, k), q in D.groupby(['test', 'kind']):
    a = A[(A.test == t) & (A.kind == k)].pivot(index='unseen', columns='model', values='auc'); q = q.assign(d=q.auc_iii-q.auc_ii); p = q.pivot_table(index='rep', columns='unseen', values='d').dropna()
    for r in p.columns: G.append(dict(test=t, kind=k, unseen=r, diff=a.iii[r]-a.ii[r], lo=p[r].quantile(.025), hi=p[r].quantile(.975)))
    if p.shape[1] > 1: G.append(dict(test=t, kind=k, unseen='mean', diff=(a.iii-a.ii).mean(), lo=p.mean(axis=1).quantile(.025), hi=p.mean(axis=1).quantile(.975)))
G = pd.DataFrame(G); G.to_csv(m.O+'partA_climate_gain.csv', index=False, float_format='%.4g')
pd.set_option('display.width', 220); print(A[['test', 'unseen', 'kind', 'model', 'n_cases', 'auc', 'cap1', 'cap5', 'n_in5', 'watched_km2_5', 'empty_km2_5']].round(3).to_string()); print(G.round(3).to_string())
