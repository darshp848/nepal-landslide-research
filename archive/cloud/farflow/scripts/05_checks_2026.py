"""Reported last: the two 2026 events (never used above). Also: does the predicted path follow the mapped one? (check only)
usage: 05_checks_2026.py work_out_dir downloads rgi.zip paths_dir outdir"""
import sys, json, os, importlib.util, math
import numpy as np, pandas as pd, shapefile
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
WO, DL, RG, PD, O = sys.argv[1:6]
here = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x', WO+'/cases_frozen.csv', RG, PD+'/tmp26']
sp = importlib.util.spec_from_file_location('paths03', here+'/03_paths.py'); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
rows = []; L = {}
for n, la, lo, V in (('Langtang Lirung, 26 Aug 2026', 28.288, 85.527, 100e6), ('Chamar, 10-11 Oct 2026', 28.5336, 84.9345, 13e6)):
    b = M.Box(la, lo, 'Himalaya', 'Copernicus'); o = b.run(la, lo); L[n] = o.pop('_line'); rows.append(dict(event=n, volume_m3=V, **o))
T = pd.DataFrame(rows)
D = pd.read_csv(O+'/cases_with_measures.csv'); E = D[(D.reaches_river == True) & D.outcome.isin(['yes', 'no'])].copy(); E['y'] = (E.outcome == 'yes')*1
f = json.load(open(O+'/final_model.json'))['features']
def feat(X, V, month):
    return pd.DataFrame(dict(size=np.log10(V), fall=X.fall_m/1000, angle=X.angle500, slope=X.slope5, narrow=np.log10(X.width_m), ice=X.ice_share, water=np.log10(X.water_km2), season=1.0*pd.Series(month).between(5, 10).values))
A = feat(E, E.volume_used_m3, E.month.values); B = feat(T, T.volume_m3, [8, 10]); A = A.fillna(A.median())
sc = StandardScaler().fit(A[f]); m = LogisticRegression(C=1.0, class_weight='balanced', max_iter=500).fit(sc.transform(A[f]), E.y)
s = np.sort(m.decision_function(sc.transform(A[f]))[E.y.values == 0]); z = m.decision_function(sc.transform(B[f]))
T['rank_among_short_cases'] = np.searchsorted(s, z)/len(s); T['model_calls_long'] = T.rank_among_short_cases > .6
T['published_rule'] = ['flow' if a < 60 and g > 10 else 'dam' if a > 60 and g < 10 else 'no clear verdict' for a, g in zip(T.angle500, T.slope5)]
T['reported_outcome'] = ['long: more than 100 km (preprints and Kutoglu 2026, 10.3390/rs18213727)', 'long: dam, then flood 63 km to Arughat (Sah, preprint 10.31223/x5qj8g)']
T.to_csv(O+'/events_2026.csv', index=False); json.dump(L, open(O+'/lines_2026.json', 'w')); print(T.T.to_string())
# ---- predicted path against mapped toe in the St Elias survey
J = json.load(open(PD+'/path_lines.json')); r = shapefile.Reader(DL+'/5ec349de82ce476925e8a155/StEliasRockAvTD/StEliasRockAvTD'); s2 = shapefile.Reader(DL+'/5ec349de82ce476925e8a155/StEliasRockAvalanches/StEliasRockAvalanches', encoding='utf8'); fld = [x[0] for x in s2.fields[1:]]
hs = {q[fld.index('RA')]: (q[fld.index('Long_hs')], q[fld.index('Lat_hs')]) for q in s2.records()}; out = []
wkt = open(DL+'/5ec349de82ce476925e8a155/StEliasRockAvTD/StEliasRockAvTD.prj').read(); from pyproj import Transformer, CRS
tr = Transformer.from_crs(CRS.from_wkt(wkt), 4326, always_xy=True)
for i in range(len(r)):
    k = r.record(i)[0]; P = r.shape(i).points; lo, la = tr.transform([P[0][0], P[-1][0]], [P[0][1], P[-1][1]]); h = hs[k]; w = math.cos(math.radians(60))
    d = [math.hypot((lo[j]-h[0])*w, la[j]-h[1]) for j in (0, 1)]; j = int(d[1] > d[0]); q = np.array(J[f'STE{k:03d}'])
    out.append(np.min(np.hypot((q[:, 0]-lo[j])*w, q[:, 1]-la[j]))*111200)
out = np.array(out); print('St Elias: mapped toe to predicted path, m: median', np.median(out).round(), 'within 500 m', (out < 500).mean().round(3), 'within 1000 m', (out < 1000).mean().round(3), len(out))
pd.DataFrame(dict(case_id=[f'STE{r.record(i)[0]:03d}' for i in range(len(r))], toe_to_predicted_path_m=out.round())).to_csv(O+'/path_check_st_elias.csv', index=False)
z = D[D['list'] == 'Zhong2024']; print('Zhong cases in table', z.outcome.value_counts().to_dict(), 'wide', z.outcome_wide.value_counts().to_dict())
q = D[(D.outcome == 'yes')]; print(q[['case_id', 'name', 'angle500', 'slope5', 'width_m', 'ice_share', 'volume_used_m3']].round(2).to_string())
print('median by group'); D['g'] = np.where(D['list'].isin(['StElias', 'Chugach', 'GlacierBay']), 'survey', 'other')+' '+D.outcome; print(D[D.reaches_river == True].groupby('g')[['angle500', 'slope5', 'width_m', 'ice_share', 'fall_m', 'volume_used_m3']].median().round(2).to_string())
