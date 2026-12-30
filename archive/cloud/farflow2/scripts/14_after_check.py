"""AFTER the scores: three long cases whose coarse start point sent the path down the wrong side of the mountain, run again from a better point.
Not counted anywhere. usage: 14_after_check.py scripts_dir rgi62.zip rules.json outdir"""
import sys, json, importlib.util, numpy as np, pandas as pd
from pyproj import Transformer
S, RG, RU, O = sys.argv[1:5]; sys.argv = ['x', 'none', RG, O]
sp = importlib.util.spec_from_file_location('p3', S+'/03_paths.py'); p = importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
R = json.load(open(RU)); lo, la = Transformer.from_crs(32718, 4326, always_xy=True).transform(763307, 8523695)
T = [('NL2', 'Vajont 1963', 'Alps', 46.26724, 12.3292, 'Copernicus', 270e6, 'Vajont dam, GeoNames'), ('NL3', 'Salkantay 2020', 'Andes', la, lo, 'Copernicus', 1.5e6, 'Lake Salkantaycocha, INAIGEM report'), ('NL4', 'Casita 1998', 'Central America', 12.68321, -86.95761, 'Copernicus', 1.6e6, 'summit moved 0.006 degree south, my guess')]
out = []; L = {}
for i, n, reg, a, o, dem, v, w in T:
    q = p.Box(a, o, reg, dem).run(a, o); L[i] = q.pop('_line'); out.append(dict(case_id=i, name=n, start_from=w, lat=a, lon=o, volume_m3=v, **{k: q.get(k) for k in ('reaches_river', 'river_at_km', 'fall_m', 'ice_share', 'width_m')}, N_calls_long=bool(q['width_m'] < R['N']['W_m'])))
pd.DataFrame(out).to_csv(O+'/after_check.csv', index=False); json.dump(L, open(O+'/after_lines.json', 'w'))
print(pd.DataFrame(out).to_string())
for k, q in L.items(): print(k, [(round(x[1], 3), round(x[0], 3), x[2], round(x[3])) for x in q[::max(1, len(q)//7)]])
