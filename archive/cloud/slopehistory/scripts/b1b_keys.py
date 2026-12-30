"""Teaching examples in the history layout (Saint Elias, two listed events) and the key for part C (the two 2026 slopes and their like slopes, new codes). b1b_keys.py ROOT"""
import sys, numpy as np, pandas as pd
R = sys.argv[1]; rng = np.random.default_rng(20261226)
e = pd.read_csv(R + '/key/examples_key.csv').set_index('code').loc[['EX1', 'EX3']]
x = pd.DataFrame(dict(code=['EXH1', 'EXH2'], lon=e.lon.values, lat=e.lat.values, start=[f'{int(v[:4]) - 6}-01-01' for v in e['last']], cut=[f'{int(v[:4]) + 3}-12-31' for v in e['last']], first=e['first'].values, last=e['last'].values, area_km2=e.area_km2.values))
x.to_csv(R + '/key/examplesB_key.csv', index=False)
b = pd.read_csv(R + '/key/partB_key.csv'); c = pd.read_csv(R + '/tables/partB_cases.csv').set_index('set')
s = c.index[c.name.isin(['Langtang Lirung', 'Chamar'])]; k = b[b.set.isin(s)].sample(frac=1, random_state=3).rename(columns={'code': 'codeB'})
k['cut'] = '2025-12-31'; k.insert(0, 'code', [f'C{v}' for v in rng.choice(np.arange(100, 1000), len(k), replace=False)]); k.to_csv(R + '/key/partC_key.csv', index=False)
print(len(k), 'slopes for part C'); print('teaching answers:', [(a.code, 'year label of the event Y%02d' % (int(a['last'][:4]) - int(a.start[:4]) + 1), round(a.area_km2, 2)) for _, a in x.iterrows()])
