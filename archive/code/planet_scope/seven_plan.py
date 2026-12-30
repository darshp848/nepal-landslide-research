from pathlib import Path
import csv,json,shapely as sh
from pyproj import Transformer
from shapely.ops import transform
from shapely.geometry import mapping,shape,box
d=Path('data/planet/regional/full')
m=json.loads((d/'availability.json').read_text())
fwd=Transformer.from_crs(4326,32645,always_xy=True).transform
rev=Transformer.from_crs(32645,4326,always_xy=True).transform
patches={r['patch_id']:r for r in csv.DictReader(open('data/cloud/patches/patches_all/patches.csv',encoding='utf-8-sig'))}
radar={r['unit_id']:r for r in csv.DictReader(open('data/cloud/truthtest/truthtest_all/moving.csv'))}
sites={}
area=0
for r in csv.DictReader((d.parent/'checks.csv').open()):
 if r['decision']!='Inspect further':continue
 k=r['patch'];p=patches[k];g=transform(fwd,sh.from_wkt(p['outline_wkt']))
 ids=[r[c] for c in ('first_old','first_new','recheck_old','recheck_new')]
 rad=radar[p['unit_id']]
 print(k,rad['speed_look'],rad['years'],rad['speed_pairs_72_96d'],rad['speed_pairs_72_96d_low'],rad['speed_pairs_72_96d_high'],rad['speed_from_2020_cm_per_yr'],rad['downslope_direction_deg'],p['facing_deg'])
 assert rad['pairtest']=='passes'
 aoi=g.buffer(420,quad_segs=6).convex_hull
 for i in ids:
  assert 'ortho_analytic_4b_sr' in m[i]['bands'] and 'ortho_udm2' in m[i]['bands']
  footprint=transform(fwd,shape(m[i]['geometry']))
  assert footprint.contains(g.buffer(145))
  aoi=aoi.intersection(footprint)
 area+=aoi.area*4e-6
 req=dict(name='nepal-'+k.lower()+'-four-sr-v1',products=[dict(item_ids=ids,item_type='PSScene',product_bundle='analytic_sr_udm2')],tools=[dict(clip=dict(aoi=mapping(transform(rev,aoi))))])
 sites[k]=dict(request=req,patch=p,radar=rad,ids=ids,area=aoi.area/1e6)
print('total km2 including repeats',area)
assert len(sites)==7 and area<60
(d/'sites.json').write_text(json.dumps(sites,indent=1))
