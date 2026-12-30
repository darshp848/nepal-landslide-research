# Step 3c: put the three surveys and the far check together, write them, hash them, note the time.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, glob, pickle, json, hashlib, datetime
import s3_cases_controls as s3, s3b_far_region as sb
C, K, B, info = s3.build()
c = pd.concat([pickle.load(open(f, 'rb')) for f in sorted(glob.glob(s3.G+'far/C*.pkl'))], ignore_index=True)
t = [pickle.load(open(f, 'rb')) for f in sorted(glob.glob(s3.G+'far/T*.pkl'))]
b = pd.concat([x[1] for x in t if x[1] is not None], ignore_index=True); n = sum(x[0] for x in t)
a, ts = sb.tiles(); scale = len(a)/len(ts)
mu, sd = b.elev.mean(), b.elev.std(); rng = np.random.default_rng(s3.SEED)
for d in (c, b): d['elev_z'] = (d.elev-mu)/sd
c.insert(0, 'region', 'HMA'); b.insert(0, 'region', 'HMA'); b.insert(1, 'set', 'main')
b['x'], b['y'] = b.lon*111.2e3*np.cos(np.radians(b.lat)), b.lat*111.2e3; c['x'], c['y'] = c.lon*111.2e3*np.cos(np.radians(c.lat)), c.lat*111.2e3
for d in (b, c): d['block'] = ['HMA_%d_%d' % (np.floor(i*2), np.floor(j*2)) for i, j in zip(d.lat, d.lon)]
b['cell_km2'] = n*.0081*scale/len(b)
far = np.array([np.hypot((c.lat-i)*111.2, (c.lon-j)*111.2*np.cos(np.radians(i))).min() > 1 for i, j in zip(b.lat, b.lon)])
# climate of the 30 years before 2010 for cases and controls alike in this check region
F = b[far].sample(50*len(c), replace=True, random_state=s3.SEED).reset_index(drop=True); F['matched_case'] = np.repeat(c.id.values, 50)
for q in s3.CLIM: c[q] = c[q+'_map']
c['note'] = 'catalogue point, not a survey'
C, K, B = pd.concat([C, c], ignore_index=True), pd.concat([K, F.drop(columns='cell_km2')], ignore_index=True), pd.concat([B, b], ignore_index=True)
for d in (C, K, B):
    d['dh0010'] = d.dh0010.fillna(d.groupby('region').dh0010.transform('median'))
    for q in ('dist_thin', 'dist_thin_map'):
        if q in d: d[q] = d[q].clip(upper=20000)   # some Asian tiles hold no strongly thinning ice at all
b = B[B.region == 'HMA'].sample(60000, random_state=s3.SEED); B = pd.concat([B[B.region != 'HMA'], b.assign(cell_km2=b.cell_km2*(B.region == 'HMA').sum()/60000)], ignore_index=True)
B = B[['region', 'set', 'x', 'y', 'lon', 'lat', 'cell_km2']+s3.TERR+s3.CLIM+s3.SHAKE]
for q in B.columns[4:]: B[q] = B[q].astype('float32')
info['HMA'] = dict(cases=len(c), tiles_with_ice=len(a), tiles_drawn=len(ts), watched_ground_km2=n*.0081*scale, cases_in_domain=int(((c.slope >= 30) & (c.dist_ice <= 1000)).sum()), cases_near_ice=int((c.dist_ice <= 1000).sum()), cases_slope_ge_30=int((c.slope >= 30).sum()), elev_mean=mu, elev_sd=sd, map_year=2010)
O = s3.OUT; C.to_csv(O+'cases.csv', index=False, float_format='%.6g'); K.to_csv(O+'controls.csv', index=False, float_format='%.6g'); B.to_parquet(O+'background_ground.parquet', index=False, compression='zstd')
json.dump(dict(model_i=s3.SIMPLE, model_ii=s3.TERR, model_iii=s3.TERR+s3.CLIM, shaking=s3.SHAKE), open(O+'features.json', 'w'), indent=1)
json.dump(dict(folds=[dict(train=[q for q in s3.REGS if q != r], test=r) for r in s3.REGS], far_check=dict(train=s3.REGS, test='HMA'), seed=s3.SEED, controls_per_case=s3.N_CTRL), open(O+'split.json', 'w'), indent=1)
json.dump(info, open(O+'regions.json', 'w'), indent=1, default=float)
H = {f: hashlib.sha256(open(O+f, 'rb').read()).hexdigest() for f in ('METHOD_AB.md', 'cases.csv', 'controls.csv', 'background_ground.parquet', 'features.json', 'split.json', 'regions.json')}
D = os.path.dirname(os.path.abspath(__file__))+'/'; S = {f: hashlib.sha256(open(D+f, 'rb').read()).hexdigest() for f in ('s3_cases_controls.py', 's4_models.py', 's5_times.py')}
json.dump(dict(frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), note='written before any model was fitted; replaces a first freeze of 08:02 UTC (no model had been fitted on it either): distances to thinning ice capped at 20 km, background thinned to 60,000 cells a region', sha256=H, scripts_sha256=S), open(O+'HASHES.json', 'w'), indent=1)
print(open(O+'HASHES.json').read()); print(info['HMA']); print(len(C), len(K), len(B)); print(K[K.region == 'HMA'][s3.TERR+s3.CLIM].mean().round(2).to_dict()); print(C[C.region == 'HMA'][s3.TERR+s3.CLIM].mean().round(2).to_dict()); print(C[s3.TERR+s3.CLIM].isna().sum().sum(), K[s3.TERR+s3.CLIM].isna().sum().sum(), B[s3.TERR+s3.CLIM].isna().sum().sum())
