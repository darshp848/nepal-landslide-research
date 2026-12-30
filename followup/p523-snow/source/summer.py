"""Exploratory common optically bare subpixels at both ends of uninterrupted NISAR intervals."""
from chain import *
from pyproj import Transformer
from rasterio import Affine
from scipy.spatial import ConvexHull
from functools import lru_cache
@lru_cache(None)
def load_optical(name):
 if name=='20260812':
  with np.load(D/'s2_extract.py.npz') as src:
   q=src['scl'];grid=Affine(*src['grid'][:6])
  return np.isin(q,[4,5]),q==11,grid
 key=next(v['scene'] for v in read(D/'hls.csv') if v['date']==name)
 def load(b):
  with np.load(D/'hls_chips'/(key+'_'+b+'.npz')) as src:return src['z'].astype('int32'),Affine(*src['grid'][:6])
 q,t=load('Fmask');g,t1=load('B03');s,t2=load('B06');assert t==t1==t2
 ok=(q&47)==0;v=(g>=500)&(s>0);nd=(g-s)/np.maximum(g+s,1)
 return ok&((q&16)==0)&v&(nd<=.25),ok&(((q&16)>0)|(v&(nd>=.4))),t
@lru_cache(None)
def mask(g,date):
 x0,y0,nx,ny,crs=g
 x,y=np.meshgrid(x0+80*np.arange(nx),y0-80*np.arange(ny))
 dx,dy=np.meshgrid(np.arange(-35,40,10),np.arange(-35,40,10))
 e,n=Transformer.from_crs(crs,32645,always_xy=True).transform(x[...,None]+dx.ravel(),y[...,None]+dy.ravel())
 bare,snow,t=load_optical(date);i,j=(~t)*(e,n);i,j=[np.floor(z).astype(int) for z in (i,j)]
 h,w=bare.shape;ok=(i>=0)&(i<w)&(j>=0)&(j<h)
 i=np.clip(i,0,w-1);j=np.clip(j,0,h-1)
 return np.stack([np.mean(z[j,i]&ok,axis=-1) for z in [bare,snow]])
def summarize_span(part,stack,a0,a1):
 g=stack[0][0];poly,bg,mat,ctrl=old.setup(idx,*g)
 mm=np.sum([q[1] for q in stack],axis=0)
 assert all(v[0]==g for v in stack)
 A,B=mask(g,a0),mask(g,a1)
 for cut in [0,.60,.80,.95]:
  b=(A[0]>=cut)&(B[0]>=cut)&(A[1]<=.05)&(B[1]<=.05) if cut else np.ones_like(poly)
  filtered=[(v[0],np.where(b,v[1],np.nan),np.where(b,v[2],np.nan),v[3]) for v in stack]
  # chain.summarize checks full-sample single links against the source, so masked links use a local implementation below.
  live=np.isfinite(mm)&b;ref=bg&live;t=poly&live;req=max(4,math.ceil(.4*poly.sum()))
  r=dict(track=part[0]['track'],opt0=a0,opt1=a1,start=part[0]['start'],end=part[-1]['end'],lag0=(day(part[0]['start'])-day(a0)).days,lag1=(day(part[-1]['end'])-day(a1)).days,days=(day(part[-1]['end'])-day(part[0]['start'])).days,cut=cut,nt=t.sum(),sites=poly.sum(),min_n=req,nr=ref.sum())
  xy=mat[ref,1:3]
  if len(xy)>=80:
   hull=ConvexHull(xy)
   r.update(quadrants=len(np.unique((xy[:,0]>0)*2+(xy[:,1]>0))),in_hull=int((hull.equations[:,-1]<=0).all()))
  r['support']='low'
  if t.sum()>=req and ref.sum()>=80:
   e=robust(mat,ref,mm);sraw=np.sum([v[2] for v in stack],axis=0);er=robust(mat,ref,sraw)
   if e is not None:
    r['support']='ok'
    dist=distance_transform_edt(~poly)*80;ring=live&(dist>160)&(dist<=480)
    ctrlvals=[np.median(e[m&live]) for m in ctrl if (m&live).sum()>=req]
    r.update(fixed_mm=rnd(np.median(e[t])),near_mm=rnd(np.median(mm[t])-np.median(mm[ring])) if ring.sum()>=20 else '',median_mm=rnd(np.median(mm[t])-np.median(mm[ref])),noion_mm=rnd(np.median(er[t])) if er is not None else '',n_near=ring.sum(),positive=int((e[t]>0).sum()),ctrl=len(ctrlvals),p90=rnd(np.percentile(np.abs(ctrlvals),90)) if len(ctrlvals)>=4 else '')
  yield r
def split(part,stack,lo,hi):
 # Once fitted on total, fix reference inlier set and x,y,height design for additive subinterval comparisons.
 a,bg,mat,_=old.setup(idx,*stack[0][0])
 s=np.sum([v[1] for v in stack],axis=0);live=np.isfinite(s);t=a&live;ref=bg&live
 ring=(distance_transform_edt(~a)*80>160)&(distance_transform_edt(~a)*80<=480)&live
 for _ in range(2):
  coef=np.linalg.lstsq(mat[ref],s[ref],rcond=None)[0];e=s-mat@coef;v=e[ref];med=np.median(v);scale=max(.2,np.median(abs(v-med))*1.4826)
  ref=bg&live&(abs(e-med)<3.5*scale)
 assert ref.sum()>=80
 def linear(x):return x-mat@np.linalg.lstsq(mat[ref],x[ref],rcond=None)[0]
 summ=linear(s)
 m=np.sum([u[1] for r,u in zip(part,stack) if r['start']>=lo and r['end']<=hi],axis=0)
 shared=linear(m)
 assert np.allclose((shared+linear(s-m))[t],summ[t])
 return dict(track=part[0]['track'],start=part[0]['start'],end=part[-1]['end'],inside_start=lo,inside_end=hi,nt=t.sum(),total_median=rnd(np.median(summ[t])),total_mean=rnd(summ[t].mean()),inside_mean=rnd(shared[t].mean()),outside_mean=rnd((summ-shared)[t].mean()),outside_pos=int(((summ-shared)[t]>0).sum()),near_total_mean=rnd(s[t].mean()-s[ring].mean()),near_inside_mean=rnd(m[t].mean()-m[ring].mean()))
def main():
 links=read(D/'links.csv');records=read(D/'input_edges.csv');allrows=[];parts=[]
 for cid in ['0','5','8']:
  dates=sorted({v[z] for v in links if v['chain']==cid for z in ['start','end']})
  part=sorted([v for v in records if v['track']==next(x['track'] for x in links if x['chain']==cid) and v['start'] in dates and v['end'] in dates and v['why']=='ok'],key=lambda x:x['start'])
  assert len(part)==len(dates)-1
  stack=[chip(v) for v in part]
  for a0,a1 in [('20260701','20260812'),('20260615','20260812'),('20260615','20260701')]:
   i,j=[min(range(len(dates)),key=lambda n:abs(day(dates[n])-day(date))) for date in (a0,a1)]
   if i>=j or max(abs((day(dates[n])-day(d)).days) for n,d in [(i,a0),(j,a1)])>7:continue
   allrows.extend(summarize_span(part[i:j],stack[i:j],a0,a1))
   if a0=='20260701':parts.append(split(part,stack,dates[i],dates[j]))
 write('spatial.csv',allrows);write('split.csv',parts)
if __name__=='__main__':main()

