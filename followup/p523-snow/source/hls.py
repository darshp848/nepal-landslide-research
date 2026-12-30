"""NASA Harmonized Landsat QA summary on exact 30m cells. Keep source access local."""
from hls_probe import *
import shapely as sh, numpy as np, rasterio as rio, csv,datetime as dt
from pyproj import Transformer
from rasterio.features import geometry_window
from shapely.geometry import Point
tf=Transformer.from_crs(4326,32645,always_xy=True).transform
site=next(r for r in json.loads((D.parent/'sites.json').read_text()) if r['patch_id']=='P523')
geom=sh.transform(sh.from_wkt(site['outline_wkt']),tf,interleaved=False)
center=Point(*tf(85.06045,28.70111));extent=center.buffer(1810)
cache=D/'hls_chips';cache.mkdir(exist_ok=True)
def chip(id,band):
 path=cache/(id+'_'+band+'.npz')
 if path.exists():
  with np.load(path) as z:return z['z'],rio.Affine(*z['grid'][:6])
 import time
 for attempt in range(4):
  try:
   f=remote.RangeFile(urls[id][band],block=65536,threads=1);break
  except PermissionError as exc:
   if not str(exc).startswith(('HTTP 502','HTTP 503','HTTP 504')) or attempt==3:raise
   print(id,band,'transient',str(exc)[:8],flush=True)
   time.sleep(2**(attempt+1))
 try:
  hdr=f.read(16384)
  with tifffile.TiffFile(io.BytesIO(hdr)) as t:
   p=t.pages[0];assert p.shape==(3660,3660) and p.tilewidth==p.tilelength==256
   off,count=p.dataoffsets,p.databytecounts
  assert min(off)>len(hdr) and f.size<70000000
  with rio.io.MemoryFile() as m:
   m.write(hdr);m.seek(f.size-1);m.write(b'\0')
   with m.open() as ds:
    assert ds.crs.to_epsg()==32645 and ds.res==(30,30)
    w=geometry_window(ds,[extent]);grid=ds.window_transform(w);(t,b),(l,r)=w.toranges()
   spans=[]
   for y in range(t//256,(b-1)//256+1):
    for x in range(l//256,(r-1)//256+1):
     i=y*15+x;spans.append((off[i],count[i]))
   f.prefetch(spans)
   for start,n in spans:
    f.seek(start);m.seek(start);m.write(f.read(n))
   with m.open() as ds:z=ds.read(1,window=w)
   np.savez_compressed(path,z=z,grid=tuple(grid));return z,grid
 finally:f.pool.shutdown()
def calculate(key):
 qa,t=chip(key,'Fmask');iy,ix=np.indices(qa.shape);x,y=t*(ix+.5,iy+.5);p=sh.points(x,y)
 d=sh.distance(p,geom);e=sh.distance(p,center)
 T=sh.contains(geom,p);R=(e>=600)&(e<=1800)&(d>240);C=(d>160)&(d<=480)
 names={'T':T,'R':R,'C':C}
 valid=(qa&47)==0
 snow=valid&((qa&16)!=0);dry=valid&~snow
 date=dt.datetime.strptime(key.split('.')[3][:7],'%Y%j').strftime('%Y%m%d')
 out=dict(date=date,scene=key,valid_T=round(valid[T].mean()*100,2),valid_R=round(valid[R].mean()*100,2),spectral=0)
 if min(out['valid_T'],out['valid_R'])>=40 and dry[T].mean()>=.2 and dry[R].mean()>=.2:
  green,t1=chip(key,'B03');swir,t2=chip(key,'B06');assert t==t1==t2
  bright=(green>=500)&(swir>0)
  a=green.astype(float);b=swir.astype(float)
  ndsi=(a-b)/np.maximum(a+b,1)
  snow=snow|(valid&bright&(ndsi>=.4))
  dry=dry&bright&(ndsi<=.25)
  out['spectral']=1
 else:dry=np.zeros_like(dry)
 for k,m in names.items():
  out[k+'_snow']=round(100*snow[m].mean(),2)
  out[k+'_bare']=round(100*dry[m].mean(),2)
 return out
if __name__=='__main__':
 keys=sorted(urls,key=lambda x:(not ('2026140'<=x.split('.')[3][:7]<='2026275'),x))
 if '--test' in sys.argv:keys=keys[:1]
 if '--qa' in sys.argv:keys=sorted(urls)
 for j,k in enumerate(keys):
  try:
   if '--qa' in sys.argv:
    v,t=chip(k,'Fmask')
    if j%5==0:print(j,k,flush=True)
    continue
   r=calculate(k)
   if '--test' in sys.argv:print(r);continue
   with (D/'hls.csv').open('w' if j==0 else 'a',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(r))
    if j==0:w.writeheader()
    w.writerow(r)
   if j%8==0:print(j,k,flush=True)
  except Exception as e:
   import traceback
   print(type(e).__name__,k,[r.lineno for r in traceback.extract_tb(e.__traceback__)],str(e)[:8] if str(e).startswith('HTTP ') else '',flush=True);sys.exit(1)


