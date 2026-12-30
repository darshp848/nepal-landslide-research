import os
for v in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','GDAL_NUM_THREADS'):os.environ[v]='1'
import numpy as np, rasterio as rio, shapely as sh,csv,json,sys
from pathlib import Path
from rasterio.features import rasterize
from rasterio.transform import from_origin
from pyproj import Transformer,Proj
from scipy.ndimage import distance_transform_edt,minimum_filter,gaussian_filter
from scipy.signal import correlate
D=Path(__file__).resolve().parent
sites=json.loads((D/'sites.json').read_text());orders=json.loads((D/'orders.json').read_text())
fwd=Transformer.from_crs(4326,32645,always_xy=True).transform
def write(f,z):
 with (D/(f+'.csv')).open('w',newline='') as p:
  w=csv.DictWriter(p,fieldnames=z[0].keys());w.writeheader();w.writerows(z)
def load(p):
 k=p['patch_id'];r=orders[k];folder=D/(D/(k+'.verified')).read_text().strip()
 paths=list(folder.rglob('*.tif'))
 assert len(paths)==2*len(r['ids']),(k,len(paths))
 geom=sh.transform(sh.from_wkt(p['outline_wkt']),fwd,interleaved=False)
 x,y,X,Y=geom.bounds
 l,b=np.floor(np.array([x,y])/3)*3-402
 w,h=np.ceil([(X+402-l)/3,(Y+402-b)/3]).astype(int)
 T=from_origin(l,b+h*3,3,3)
 mask=rasterize([geom],(h,w),transform=T).astype(bool)
 def read(path,n):
  with rio.open(path) as src:
   assert src.count==n and src.res==(3.,3.) and src.crs.to_epsg()==32645,(src.res,src.crs,src.count)
   dx,dy=(~T)*(src.transform.c,src.transform.f)
   assert np.allclose([dx,dy],np.round([dx,dy]),atol=.001)
   return src.read(window=rio.windows.Window(-round(dx),-round(dy),w,h),boundless=True,fill_value=0)
 ims=[];info=[]
 for i,id in enumerate(r['ids']):
  sr,=[t for t in paths if t.name.startswith(id) and 'udm' not in t.name.lower()]
  ud,=[t for t in paths if t.name.startswith(id) and 'udm' in t.name.lower()]
  bands=read(sr,4); q=read(ud,8)
  valid=np.all(bands>0,axis=0)&(q[7]==0)
  ok=(q[0]==1)&valid
  bright=(bands[1]>4500)&(bands[2]>4000)
  pct=lambda m:round(100*float(m[mask].mean()),2)
  info.append(dict(site=k,index=i,scene=id,valid=pct(valid),udmclear=pct(ok),bright=pct(bright),snow=pct(q[1]>0),cloud=pct(q[5]>0),shadow=pct(q[2]>0),screen=pct(ok&~bright)))
  ims.append((bands,ok&~bright,valid))
 write(k+'_quality',info)
 print(k,'index clear screened snow cloud',[(r['index'],round(r['udmclear']),round(r['screen']),round(r['snow']),round(r['cloud'])) for r in info])
 return ims,mask
def match(a,b,m):
 w=m.astype(float);a=(a-a[m].mean())*w
 if a[m].std()<15:return
 def dot(x,y):return correlate(x,y,mode='valid',method='fft')
 ss=dot(b*b,w)-dot(b,w)**2/w.sum()
 z=dot(b,a)/np.sqrt(np.maximum(ss,1)*(a*a).sum())
 y,x=np.unravel_index(z.argmax(),z.shape)
 if not (0<x<10 and 0<y<10):return
 def frac(l,c,r):return .5*(l-r)/(l+r-2*c) if l+r<2*c else 0.
 return 3*(x-5+frac(*z[y,x-1:x+2])),-3*(y-5+frac(*z[y-1:y+2,x])),z[y,x]
def measure(p,ims,mask,extra=False):
 k=p['patch_id']; h,w=mask.shape
 d=distance_transform_edt(~mask)*3;win=[];counts=[]
 pairs=[(0,1),(4,5),(6,7)]+([(2,3),(3,8),(2,8),(2,9),(9,3)] if k=='P179' else [(1,2),(2,3),(1,3)])
 if extra:
  pairs=[(0,2),(0,9),(1,2),(1,9)] if k=='P179' else [(0,2)]
  k=k+'_extra'
 for channel,band in [(2,'red'),(3,'nir')]:
  plane=[gaussian_filter(v[0][channel].astype(float),.75)-gaussian_filter(v[0][channel].astype(float),3) for v in ims]
  for mode,flag in [('screened',1),('relaxed',2)]:
   if mode=='relaxed' and band=='nir':continue
   for i,j in pairs:
    a,b=plane[i],plane[j]
    ok=ims[i][flag]&ims[j][flag]
    good=minimum_filter(ims[i][flag],5)&minimum_filter(ims[j][flag],15)
    code=dict(site=k,i=i,j=j,band=band,mode=mode)
    cnt=dict(**code,clear=round(100*ok[mask].mean(),2),support=round(100*good[mask].mean(),2),potential=0,eligible=0)
    for y in range(14,h-45,32):
     for x in range(14,w-45,32):
      z=np.s_[y:y+32,x:x+32];m=mask[z]
      if m.mean()>=.40:kind='T';cnt['potential']+=1
      elif d[z].min()>=120 and d[z].max()<=390:kind='B';m=np.ones_like(m)
      else:continue
      g=good[z]&m
      if g.sum()<m.sum()*.65:continue
      if kind=='T':cnt['eligible']+=1
      hit=match(a[z],b[y-5:y+37,x-5:x+37],g)
      if hit is None:continue
      dx,dy,ncc=hit
      win.append(dict(**code,kind=kind,x=x+16,y=y+16,east=round(dx,6),north=round(dy,6),ncc=round(ncc,6),px=g.sum()))
    counts.append(cnt)
 write(k+'_windows',win);write(k+'_pairs',counts)
 print(k,len(win),'windows')
if __name__=='__main__':
 for p in sites:
  if not (D/(p['patch_id']+'.verified')).exists():continue
  ims,m=load(p)
  if '--measure' in sys.argv:measure(p,ims,m,'--extra' in sys.argv)


