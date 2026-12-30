"""Catalog only, over seven clip footprints. Keep standard quality, downloadable SR."""
import planet,json
from pathlib import Path
d=Path('data/planet/regional/full')
sites=json.loads((d/'sites.json').read_text())
d=d/'holdout';d.mkdir(exist_ok=True)
geom=dict(type='MultiPolygon',coordinates=[s['request']['tools'][0]['clip']['aoi']['coordinates'] for s in sites.values()])
api=planet.Planet()
for year in [2021,2025,2020,2022,2024,2023,2026]:
 path=d/f'{year}.jsonl'
 if path.exists():continue
 flt=dict(type='AndFilter',config=[
  dict(type='GeometryFilter',field_name='geometry',config=geom),
  dict(type='StringInFilter',field_name='quality_category',config=['standard']),
  dict(type='StringInFilter',field_name='instrument',config=['PSB.SD']),
  dict(type='RangeFilter',field_name='cloud_cover',config=dict(lte=.15)),
  dict(type='DateRangeFilter',field_name='acquired',config=dict(gte=f'{year}-10-01T00:00:00Z',lt=f'{year}-12-16T00:00:00Z'))])
 (d/f'{year}.filter.json').write_text(json.dumps(flt))
 out=[]
 for r in api.data.search(['PSScene'],search_filter=flt,sort='acquired asc',limit=7000):
  p=r['properties']
  if not p.get('ground_control'):continue
  if not all('assets.'+b+':download' in r['_permissions'] and b in r['assets'] for b in ['ortho_analytic_4b_sr','ortho_udm2']):continue
  rec=dict(id=r['id'],geometry=r['geometry'],**{k:p.get(k) for k in ['cloud_cover','acquired','satellite_azimuth','view_angle','sun_azimuth','sun_elevation','instrument','snow_ice_percent','clear_percent','strip_id']})
  out.append(json.dumps(rec))
 print(year,len(out),flush=True)
 assert 0<len(out)<7000
 path.write_text('\n'.join(out))

