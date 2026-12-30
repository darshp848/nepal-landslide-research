from seven_compare import d,sites,write,date
import json,math,shapely as sh,collections
from pyproj import Transformer
import numpy as np
from pathlib import Path
from shapely.geometry import shape
d=d/'holdout'
fwd=Transformer.from_crs(4326,32645,always_xy=True).transform
def geom(g):return sh.transform(g,fwd,interleaved=False)
def xy(x,y):return ((x+180)*16384/360,(1-math.asinh(math.tan(math.radians(y)))/math.pi)*8192)
def sat(r):
 z=math.radians(r['satellite_azimuth'])
 return [math.sin(z)*r['view_angle'],math.cos(z)*r['view_angle']]
pool={}
for f in sorted(d.glob('20??.jsonl')):
 for r in map(json.loads,f.read_text().splitlines()):
  if any(r[k]==None for k in ('sun_elevation','sun_azimuth','view_angle','satellite_azimuth')):continue
  pool[r['id']]=r
gs=geom(sh.from_geojson([json.dumps(i['geometry']) for i in pool.values()]))
pairs={};tiles=set();bounds={}
for k,s in sites.items():
 gg=sh.from_wkt(s['patch']['outline_wkt']);g=geom(gg)
 w,south,e,n=gg.bounds
 x1,y1=xy(w-.00055,n+.00048);x2,y2=xy(e+.00055,south-.00048)
 bounds[k]=[int(x1),int(y1),int(x2),int(y2)]
 candidates=[i for i,m in zip(pool,sh.contains(gs,g.buffer(240))) if m and i[:8] not in [id[:8] for id in s['ids']]]
 choices=[]
 for i in candidates:
  for j in candidates:
   if int(j[:4])-int(i[:4])<3:continue
   a,b=pool[i],pool[j]
   look=math.dist(sat(a),sat(b));sun=math.hypot(.7*(a['sun_azimuth']-b['sun_azimuth']),a['sun_elevation']-b['sun_elevation'])
   days=abs((date(i).replace(year=2020)-date(j).replace(year=2020)).days)
   if look>2 or sun>7 or days>15:continue
   cost=look+.14*sun+.05*days+4*max(a['cloud_cover'],b['cloud_cover'])+.012*max(x['snow_ice_percent'] or 0 for x in [a,b])
   choices.append((round(cost,4),i,j,round(look,3),round(sun,3),days))
 chosen=[];used=set()
 for c in sorted(choices):
  both=set(c[1:3])
  if len(used|both)>70:continue
  chosen.append(c);used.update(both)
 for id in used:
  for x in range(int(x1),int(x2)+1):
   for y in range(int(y1),int(y2)+1):tiles.add((id,x,y))
 print(k,dict(collections.Counter(i[:4] for i in candidates)),len(choices),len(chosen),len(used),chosen[:1])
 pairs[k]=chosen
print('tiles',len(tiles))
(d/'pairs.json').write_text(json.dumps(pairs))
(d/'bounds.json').write_text(json.dumps(bounds))
import csv
with (d/'tiles.csv').open('w',newline='') as f:
 a=csv.writer(f);a.writerow(['scene','x','y']);a.writerows(sorted(tiles))

