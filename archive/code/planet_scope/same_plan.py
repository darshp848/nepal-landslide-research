"""Additional images selected from metadata and single-frame brightness, no displacement or rate scores."""
from seven_compare import d,sites,date
import csv,math,json
from PIL import Image
from rasterio.features import rasterize
from affine import Affine
import shapely as sh
from shapely.geometry import mapping,shape
import numpy as np
h=d/'holdout'
pool={r['id']:r for f in h.glob('20??.jsonl') for r in map(json.loads,f.read_text().splitlines())}
def xy(x,y):return ((x+180)*16384/360*256,(1-np.arcsinh(np.tan(np.radians(y)))/np.pi)*8192*256)
bounds=json.loads((h/'bounds.json').read_text());pairs=json.loads((h/'pairs.json').read_text())
out={};flags=[]
for k,s in sites.items():
 x,y,u,v=bounds[k];assert x==u and y==v
 geom=sh.transform(sh.from_wkt(s['patch']['outline_wkt']),xy,interleaved=False)
 mask=rasterize([geom],(256,256),transform=Affine.translation(x*256,y*256)).astype(bool)
 def penalty(i):
  tile=d.parent/'preview'/f'{i}_{x}_{y}.png'
  if not tile.is_file():return 99.
  with Image.open(tile) as img:
   z=np.array(img.convert('L'))[mask]
   valid=np.array(img.convert('RGBA'))[mask,3].mean()/255
  return round(6*float((z>=220).mean())+3*float((z<22).mean())+20*(1-valid),4)
 scores={i:penalty(i) for p in pairs[k] for i in p[1:3]}
 rankings=[]
 for p in pairs[k]:
  for q in pairs[k]:
   if p>=q:continue
   ids=[*p[1:3],*q[1:3]]
   if any(a[:4]!=b[:4] or abs((date(a)-date(b)).days)<4 for a,b in zip(ids[:2],ids[2:])):continue
   cost=sum(scores[i] for i in ids)+p[0]+q[0]
   rankings.append((cost,ids,p,q))
 if not rankings:print('no pair',k);continue
 cost,ids,p,q=min(rankings)
 print(k,[i[:8] for i in ids],[scores[i] for i in ids],p[3:],q[3:])
 assert max(scores[i] for i in ids)<90 and set(ids).isdisjoint(s['ids'])
 aoi=shape(s['request']['tools'][0]['clip']['aoi'])
 for i in ids:aoi=aoi.intersection(shape(pool[i]['geometry']))
 assert aoi.is_valid and aoi.geom_type=='Polygon'
 req=dict(name='nepal-'+k.lower()+'-sd-check-v1',products=[dict(item_ids=ids,item_type='PSScene',product_bundle='analytic_sr_udm2')],tools=[dict(clip=dict(aoi=mapping(aoi)))])
 out[k]=dict(s,request=req,ids=ids,pair_scores=[p,q],brightness=[scores[i] for i in ids])
 for i in scores:flags.append(dict(site=k,scene=i,brightness_penalty=scores[i],selected=i in ids))
assert len(out)==7
assert not list(h.glob('*.id'))
(h/'sites.json').write_text(json.dumps(out,indent=1))
with (h/'selection.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(flags[0]));w.writeheader();w.writerows(flags)
