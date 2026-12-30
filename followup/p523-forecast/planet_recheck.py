"""Sensitivity on previously licensed imagery only. Direct intensity RGB and NIR, reciprocal tests.
Fixed-point 40m radius at every epoch. Invalid forward or backward correlations never count as motion."""
from pathlib import Path
import sys,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]))
import extract as e
from extract import np,sh,minimum_filter,distance_transform_edt
e.write=lambda *args:None
site=next(p for p in e.sites if p['patch_id']=='P523')
ims,mask=e.load(site)
dates=[v['scene'][:8] for v in csv.DictReader((D.parents[1]/'P523_quality.csv').open())]
geom=sh.transform(sh.from_wkt(site['outline_wkt']),e.fwd,interleaved=False)
l,b=np.floor(np.array(geom.bounds[:2])/3)*3-402
y,x=np.indices(mask.shape);X=l+3*(x+.5);Y=b+3*(mask.shape[0]-y-.5)
y0,x0=np.unravel_index(np.argmin((X-310600)**2+(Y-3176360)**2),X.shape)
d=distance_transform_edt(~mask)*3
axis=np.array([np.sin(np.radians(26.0586)),np.cos(np.radians(26.0586))])
rad=14;indices=range(-rad,rad+1)
def pick(a,b,good,j,i):
 if j-rad-5<0 or i-rad-5<0 or j+rad+6>a.shape[0] or i+rad+6>a.shape[1]:return None
 z=np.s_[j-rad:j+rad+1,i-rad:i+rad+1];full=np.s_[j-rad-5:j+rad+6,i-rad-5:i+rad+6]
 m=(X[z]-(310600+(i-x0)*3))**2+(Y[z]-(3176360-(j-y0)*3))**2<=40**2
 g=m&good[z]
 if g.sum()<.75*m.sum():return None
 hit=e.match(a[z],b[full],g)
 return np.array(hit) if hit is not None else None
def test(a,b,ma,mb,j,i):
 u=pick(a,b,ma,j,i);v=pick(b,a,mb,j,i)
 if u is None or v is None:return 'support_or_peak',None,None
 cc=min(u[2],v[2])
 if cc<.70:return 'low_correlation',cc,None
 if np.linalg.norm(u[:2]+v[:2])>1.5:return 'reverse_mismatch',cc,None
 return 'ok',cc,(u[:2]-v[:2])/2
out=[]
for i,j in [(0,1),(0,2),(1,2),(2,3),(4,5),(6,7)]:
 ma=ims[i][1]&minimum_filter(ims[j][1],11);mb=ims[j][1]&minimum_filter(ims[i][1],11)
 for band in ['RGB','NIR']:
  a,b=[v[0][:3].mean(axis=0) if band=='RGB' else v[0][3].astype(float) for v in (ims[i],ims[j])]
  result,c,val=test(a,b,ma,mb,y0,x0)
  ctl=[]
  for y1 in range(22,mask.shape[0]-20,30):
   for x1 in range(22,mask.shape[1]-20,30):
    if 160<d[y1,x1]<=350:
     status,_,z=test(a,b,ma,mb,y1,x1)
     if status=='ok':ctl.append(z)
  r=dict(start=dates[i],end=dates[j],band=band,min_corr=round(c,4) if c is not None else '',nref=len(ctl),point=result,along_m='',across_m='',p90_abs_m='')
  if len(ctl)>=8:
   bg=np.median(ctl,axis=0);r['p90_abs_m']=round(np.percentile(abs((ctl-bg)@axis),90),3)
   if result=='ok':
    r.update(along_m=round((val-bg)@axis,3),across_m=round((val-bg)@np.array([axis[1],-axis[0]]),3))
  print(*r.values());out.append(r)
with (D/'planet.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
