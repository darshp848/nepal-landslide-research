from pathlib import Path
import numpy as np,shapely as sh,pyogrio,csv,json,rasterio
from shapely.affinity import translate
from pyproj import Transformer
from rasterio.features import rasterize
D=Path(__file__).resolve().parent
def tr(g):return sh.transform(g,Transformer.from_crs(4326,32645,always_xy=True).transform,interleaved=False)
_,_,g,_=pyogrio.raw.read('data/nisar/holdout/rgi_all.gpkg',columns=[],bbox=(85,28.6,85.3,28.8))
G=tr(sh.force_2d(sh.from_wkb(g)))
sites=json.loads((D/'sites.json').read_text())
radar=list(csv.DictReader(open(D/'radar.csv')))
patches={r['patch_id']:tr(sh.from_wkt(r['outline_wkt'])) for r in csv.DictReader(open('data/cloud/patches/patches_all/patches.csv',encoding='utf-8-sig')) if r['kind']=='flagged' and r['survives_any_year_left_out']=='yes'}
out=[]
with rasterio.open('data/radar/dem30.tif') as dem:
 for p in sites:
  k=p['patch_id'];a=tr(sh.from_wkt(p['outline_wkt']))
  for i in range(8):
   q=translate(a,round(15*np.cos(i*np.pi/4))*80,-round(15*np.sin(i*np.pi/4))*80)
   gg=G[sh.intersects(G,q)]
   overlap=sh.area(q.intersection(sh.union_all(gg)))/q.area
   others=[l for l,v in patches.items() if l!=k and v.intersects(q)]
   w=rasterio.features.geometry_window(dem,[q]);v=dem.read(1,window=w)
   h=np.median(v[rasterize([q],v.shape,transform=dem.window_transform(w)).astype(bool)])
   for t in ['048','098','149']:
    z=[r for r in radar if r['track']==t and r['site']==k and r['why']=='ok' and r['start']>='20260629' and r['end']<='20261217' and r['c'+str(i)]]
    if not z:continue
    c=sum(float(r['c'+str(i)]) for r in z);u=sum(float(r['plane']) for r in z)
    out.append(dict(site=k,track=t,ctrl='c'+str(i),direction=['E','SE','S','SW','W','NW','N','NE'][i],n=len(z),ctrl_mm=round(c,3),target_mm=round(u,3),ice_pct=round(overlap*100,1),mean_grid_median_height=round(h),other_candidates=','.join(others)))
with (D/'neighbors.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for r in out:
 if abs(r['ctrl_mm'])>abs(r['target_mm']) or r['ctrl']=='c2':print(*r.values())

