"""Serial clip validation and inputs for Relay. Only scenes with locally verified checksums."""
import os
for s in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','GDAL_NUM_THREADS'):os.environ[s]='1'
from pathlib import Path
import numpy as np, csv,json,sys
import rasterio as rio
from rasterio.features import rasterize
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
import shapely as sh
from PIL import Image
import os
d=Path('data/planet/regional/full')
if os.getenv('NEPAL_SAME')=='1':d=d/'holdout'
sites=json.loads((d/'sites.json').read_text())
fwd=Transformer.from_crs(4326,32645,always_xy=True).transform
def make(k,r):
 folder=d/(d/(k+'.verified')).read_text().strip()
 paths=list(folder.rglob('*.tif'))
 assert len(paths)==8,(folder,len(paths))
 geom=sh.transform(sh.from_wkt(r['patch']['outline_wkt']),fwd,interleaved=False)
 x,y,X,Y=geom.bounds
 l,b=np.floor(np.array([x,y])/3)*3-438
 w,h=np.ceil([(X+438-l)/3,(Y+438-b)/3]).astype(int)
 T=from_origin(l,b+h*3,3,3)
 mask=rasterize([geom],(h,w),transform=T).astype(bool)
 def read(path,n):
  with rio.open(path) as src:
   assert src.count==n and src.res==(3.,3.) and src.crs.to_epsg()==32645,(src.res,src.crs,src.count)
   dx,dy=(~T)*(src.transform.c,src.transform.f)
   assert np.allclose([dx,dy],np.round([dx,dy]),atol=.001)
   win=rio.windows.Window(-round(dx),-round(dy),w,h)
   return src.read(window=win,boundless=True,fill_value=0)
 red=[];nir=[];flags=[];info=[]
 for i,id in enumerate(r['ids']):
  sr,=[p for p in paths if p.name.startswith(id) and 'udm' not in p.name.lower()]
  ud,=[p for p in paths if p.name.startswith(id) and 'udm' in p.name.lower()]
  bands=read(sr,4); q=read(ud,8)
  valid=np.all(bands>0,axis=0)
  ok=(q[0]==1)&(q[7]==0)&valid
  bright=(bands[1]>4500)&(bands[2]>4000)
  flag=ok.astype('u1')+2*bright.astype('u1')+4*(q[1]>0).astype('u1')+8*valid.astype('u1')
  red.append(bands[2]);nir.append(bands[3]);flags.append(flag)
  pct=lambda m:round(100*float(m[mask].mean()),2)
  info.append(dict(site=k,scene=id,valid=pct(valid),clear=pct(ok),snow=pct(q[1]>0),cloud=pct(q[5]>0),shadow=pct(q[2]>0),bright=pct(bright),screened=pct(ok&~bright)))
  rgb=np.moveaxis(bands[[2,1,0]],0,2)
  img=np.uint8(255*np.sqrt(np.clip(rgb/6000.,0,1)))
  Image.fromarray(img).save(d/f'{k}_{i}.png')
  overlay=np.zeros((h,w,4),np.uint8);overlay[~ok]=[241,82,91,140];overlay[bright&ok]=[255,169,23,145];overlay[q[1]>0]=[39,130,255,155]
  Image.fromarray(overlay).save(d/f'{k}_{i}_mask.png')
 outline=[[(round(px,1),round(py,1)) for px,py in [(~T)*pt for pt in g.exterior.coords]] for g in sh.get_parts(geom)]
 (d/f'{k}_outline.json').write_text(json.dumps(dict(shape=[int(w),int(h)],paths=outline)))
 np.savez_compressed(d/(k+'.npz'),red=red,nir=nir,flags=flags,patch=mask)
 print(k,w,h,[r['screened'] for r in info])
 return info
if __name__=='__main__':
 rows=[]
 for k,r in sites.items():
  if not (d/(k+'.verified')).exists():continue
  rows.extend(make(k,r))
  if '--one' in sys.argv:break
 if len(rows)==28:
  with (d/'scenes.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print('validated',len(rows))
