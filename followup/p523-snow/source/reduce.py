"""Reduce only small authenticated NASA 80 m data chips into anonymous scalar measurements.
Run from this project using a single thread. Does not use predicted velocities."""
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','GDAL_NUM_THREADS']:os.environ[key]='1'
import pathlib,sys,json,csv
import numpy as np,shapely as sh,rasterio
from pyproj import Transformer
from functools import lru_cache
root=pathlib.Path(__file__).resolve().parent
sites=json.loads((root/'optical.txt').read_text('utf-8-sig').splitlines()[-1])
tf=Transformer.from_crs(4326,32645,always_xy=True)
def shift(a,i,j):
 b=np.roll(a,(i,j),axis=(0,1))
 if i>0:b[:i,:]=False
 if i<0:b[i:,:]=False
 if j>0:b[:,:j]=False
 if j<0:b[:,j:]=False
 return b
@lru_cache(48)
def setup(i,x0,y0,nx,ny,crs):
 tf=Transformer.from_crs(4326,crs,always_xy=True)
 q=sites[i]
 xx,yy=tf.transform(float(q['centre_lon']),float(q['centre_lat']))
 poly=sh.transform(sh.from_wkt(q['outline_wkt']),tf.transform,interleaved=False)
 X,Y=np.meshgrid(x0+np.arange(nx)*80,y0-np.arange(ny)*80)
 dx=(X-xx)/1000;dy=(Y-yy)/1000;d=np.hypot(dx,dy)
 a=sh.contains_xy(poly,X,Y)
 bg=(d>=.6)&(d<=1.8)&~sh.contains_xy(poly.buffer(240),X,Y)
 with rasterio.open(root.parent/'data/radar/dem30.tif') as dem:
  assert dem.crs.to_epsg()==32645
  t=dem.transform
  de,dn=Transformer.from_crs(crs,32645,always_xy=True).transform(X,Y)
  j=np.floor((de-t.c)/t.a).astype(int); k=np.floor((dn-t.f)/t.e).astype(int)
  w=rasterio.windows.Window(j.min(),k.min(),np.ptp(j)+1,np.ptp(k)+1)
  h=dem.read(1,window=w)[k-k.min(),j-j.min()].astype(float)
 assert np.nanmin(h)>0 and np.nanmax(h)<9000
 mat=np.stack([np.ones_like(d),dx,dy,(h-np.median(h))/1000],axis=-1)
 ctr=[]
 for rad in np.arange(8)*np.pi/4:
  c=shift(a,round(15*np.sin(rad)),round(15*np.cos(rad)))
  if c.sum()!=a.sum() or np.any(c&a):c[:]=False
  ctr.append(c)
 return a,bg,mat,ctr
def edge(z,i):
 q=sites[i];k=q['patch_id'];g=lambda n:z[k+'_'+n]
 if k+'_x' not in z:return dict(site=k,why='outside')
 x,y=g('x'),g('y')
 assert np.allclose(np.diff(x),80) and np.allclose(np.diff(y),-80)
 a,bg,mat,ctrl=setup(i,x[0],y[0],len(x),len(y),int(z["epsg"]) if "epsg" in z else 32645)
 ph=g('unwrappedPhase');cc=g('coherenceMagnitude');comp=g('connectedComponents')
 valid=np.isfinite(ph)&(ph!=0)&np.isfinite(cc)&(cc>=.4)&(comp>0)&(comp<65535)
 ion=g('ionospherePhaseScreen')
 valid &= np.isfinite(ion)
 mm=(ph.astype(float)-ion)*float(z['wl'])*1000/(4*np.pi)
 inc,A,S=np.radians([z['incidenceAngle'][i],float(q['facing_deg']),float(q['mean_slope_deg'])])
 E,N=z['losUnitVectorX'][i],z['losUnitVectorY'][i]
 proj=np.cos(inc)*np.sin(S)-np.cos(S)*(E*np.sin(A)+N*np.cos(A))
 r=dict(site=k,projection=round(float(proj),5),total=a.sum(),why='target')
 if not np.isfinite(proj) or not np.any(a&valid):return r
 u,c=np.unique(comp[a&valid],return_counts=True)
 ok=valid&(comp==u[c.argmax()])
 t=a&ok; ref=bg&ok
 r.update(n=t.sum(),ref=ref.sum())
 nmin=max(4,int(np.ceil(a.sum()*.4)))
 if t.sum()<nmin:return r
 if ref.sum()<80:r['why']='reference';return r
 sub=ref.copy()
 for j in range(3):
  coef,_,rank,_=np.linalg.lstsq(mat[sub],mm[sub],rcond=None)
  if rank!=4 or sub.sum()<80:r['why']='fit';return r
  e=mm-mat@coef;v=e[sub];med=np.median(v);scale=max(0.2,np.median(abs(v-med))*1.4826)
  sub=ref&(abs(e-med)<3.5*scale)
 def val(mask):
  m=mask&ok
  return round(float(np.median(e[m])),4) if m.sum()>=nmin else ''
 r.update(why='ok',plane=val(a),ring=round(float(np.median(mm[t])-np.median(mm[ref])),4),
          coh=round(float(np.median(cc[t])),3),raw=round(float(np.median(ph[t])-np.median(ph[ref]))*float(z['wl'])*1000/(4*np.pi),4))
 for j,m in enumerate(ctrl):r[f'c{j}']=val(m)
 for j,(dy,dx) in enumerate([(0,1),(0,-1),(1,0),(-1,0)]):r[f's{j}']=val(shift(a,dy,dx))
 return r
def reduce():
 dst=root/'edges';dst.mkdir(exist_ok=True)
 for f in sorted((root/'Lband').glob('*.npz')):
  o=dst/(f.stem+'.csv')
  if o.exists():continue
  try:
   with np.load(f,allow_pickle=False) as z:r=[edge(z,i) for i in range(len(sites))]
  except (EOFError,ValueError) as e:print(type(e).__name__,f.name);raise
  with o.open('w',newline='') as fp:
   w=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for row in r for k in row)))
   w.writeheader();w.writerows(r)
 print('edges',len(list(dst.glob('*.csv'))))
if __name__=='__main__':reduce()

