import sys
from pathlib import Path
mode=globals().get('mode','')
from pathlib import Path
import json,csv,math
import shapely as sh
from pyproj import Transformer
D=Path('data/planet/regional')
work=D/mode
work.mkdir(parents=True,exist_ok=True)
proj=Transformer.from_crs(4326,32645,always_xy=True)
src={r['patch_id']:r for r in csv.DictReader(open('data/cloud/patches/patches_all/patches.csv'))}
sel=list(csv.DictReader((work/'selection.csv').open()))
targets=[r for r in sel if r['old'] and r['kind']=='flagged']
sceneids={i[k] for i in targets for k in ('old','new')}
scenes={r['id']:sh.transform(sh.from_geojson(json.dumps(r['geometry'])),proj.transform,interleaved=False) for y in ((2019,2023,2024) if mode in ("earlier","verify") else (2019,2026)) for r in map(json.loads,(D/f'{y}.jsonl').read_text().splitlines()) if r['id'] in sceneids}
def xy(x,y):
 return ((x+180)*16384/360,(1-math.asinh(math.tan(math.radians(y)))/math.pi)*8192)
def poly(r):
 return sh.transform(sh.from_wkt(r['outline_wkt']),proj.transform,interleaved=False)
tasks=set();out=[]
for r in targets:
 a=src[r['patch']];p=poly(a);u,v=scenes[r['old']],scenes[r['new']]
 choices=[]
 for q in ([] if mode in ("follow","verify") else src.values()):
  if q['too_close']!='no' or q['matched_to_unit_id']!=a['unit_id'] or a['ice_free']!=q['ice_free']:continue
  g=poly(q).buffer(150)
  if not u.covers(g) or not v.covers(g) or p.distance(poly(q))<300:continue
  choices.append((abs(math.log(float(a['n_pixels'])/float(q['n_pixels']))),q['patch_id']))
 for i in [r['patch']]+([min(choices)[1]] if choices else []):
  w,s,e,n=sh.from_wkt(src[i]['outline_wkt']).bounds
  x1,y1=xy(w-.0011,n+.001);x2,y2=xy(e+.0011,s-.001)
  row=dict(group=r['patch'],patch=i,old=r['old'],new=r['new'],x1=int(x1),y1=int(y1),x2=int(x2),y2=int(y2))
  out.append(row)
  for x in range(int(x1),int(x2)+1):
   for y in range(int(y1),int(y2)+1):
    for scene in (r['old'],r['new']):tasks.add((scene,x,y))
for name,rows in [('footprints',out),('tiles',[dict(scene=i,x=x,y=y) for i,x,y in sorted(tasks)])]:
 with (work/(name+'.csv')).open('w',newline='') as f:
  t=csv.DictWriter(f,fieldnames=list(rows[0]));t.writeheader();t.writerows(rows)
print(len(targets),len(out)-len(targets),len(tasks),len(sceneids),len(set(r['patch'] for r in out)))
