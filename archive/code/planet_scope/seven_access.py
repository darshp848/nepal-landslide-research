import csv, json, planet
from pathlib import Path
d=Path('data/planet/regional')
out=d/'full'
out.mkdir(exist_ok=True)
ids=[r[c] for r in csv.DictReader((d/'checks.csv').open()) if r['decision']=='Inspect further' for c in ('first_old','first_new','recheck_old','recheck_new')]
assert len(ids)==len(set(ids))==28
api=planet.Planet()
flt=dict(type='StringInFilter',field_name='id',config=ids)
m={}
for i in api.data.search(['PSScene'],search_filter=flt,limit=28):
 m[i['id']]=dict(geometry=i['geometry'],instrument=i['properties']['instrument'],bands=[b for b in ('ortho_analytic_4b_sr','ortho_analytic_4b','ortho_udm2') if 'assets.'+b+':download' in i['_permissions'] and b in i['assets']])
print(len(m),set(tuple(r['bands']) for r in m.values()))
assert set(m)==set(ids)
(out/'availability.json').write_text(json.dumps(m))
