"""Step 1. Build rules N, M, B from the first-run cases only. usage: 10_rules.py first_run_dir out_dir"""
import sys, json, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
F, O = sys.argv[1:3]
D = pd.read_csv(F+'/cases.csv'); E = D[(D.reaches_river == True) & D.outcome.isin(['yes', 'no'])].copy(); E['y'] = (E.outcome == 'yes')*1
o = E[~E['list'].isin(['StElias', 'Chugach', 'GlacierBay'])]; w = np.sort(o[o.y == 0].width_m.values); k = round(.4*len(w)); W = float((w[k-1]+w[k])/2)
X = pd.DataFrame(dict(narrow=np.log10(E.width_m), size=np.log10(E.volume_used_m3), ice=E.ice_share, fall=E.fall_m/1000)); X = X.fillna(X.median())
R = {'N': dict(call_long_if='width_m < W', W_m=W, short_first_run=len(w), short_called_long=int((w < W).sum()), long_first_run=int(o.y.sum()), long_caught=int((o[o.y == 1].width_m < W).sum()))}
for n, f in (('M', json.load(open(F+'/tables/final_model.json'))['features']), ('B', ['size', 'fall'])):
    s = StandardScaler().fit(X[f]); m = LogisticRegression(C=1.0, class_weight='balanced', max_iter=500).fit(s.transform(X[f]), E.y); z = m.decision_function(s.transform(X[f])); t = float(np.quantile(z[E.y == 0], .6))
    R[n] = dict(features=f, mean=s.mean_.tolist(), sd=s.scale_.tolist(), coef=m.coef_[0].tolist(), intercept=float(m.intercept_[0]), call_long_if='score > threshold', threshold=t, share_short_called_long=float((z[E.y == 0] > t).mean()), share_long_caught=float((z[E.y == 1] > t).mean()), fitted_on=f'{len(E)} first-run cases ({int(E.y.sum())} long)')
R['M']['coef_in_final_model.json'] = json.load(open(F+'/tables/final_model.json'))['coef']; assert np.allclose(R['M']['coef'], R['M']['coef_in_final_model.json'], atol=1e-3)
json.dump(R, open(O+'/rules.json', 'w'), indent=1); print(json.dumps(R, indent=1))
