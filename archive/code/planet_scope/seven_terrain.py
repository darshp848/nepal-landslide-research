"""Compare terrain models on spatially held-out windows and separate time periods."""
import numpy as np,csv
from scipy.optimize import least_squares
from scipy.spatial import Delaunay
from pathlib import Path
def read(f):
 with open(f) as fp:return list(csv.DictReader(fp))
def save(fn,rows):
 with open(fn,'w',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
e={(r['site'],r['x'],r['y']):r for r in read('elevation.csv')}
m=[r for r in read('comparison.csv') if r['band']=='red' and r['mode']=='screened']
win=[r for r in read('matches.csv') if r['band']=='red' and r['mode']=='screened' and float(r['ncc'])>=.70]
out=[];held=[]
for r in m:
 k=r['site'];pair=r['pair'];az=np.deg2rad(float(r['bearing_deg']));axis=np.array([np.sin(az),np.cos(az)])
 w=[dict(x,**e[k,x['x'],x['y']]) for x in win if x['site']==k and x['pair']==pair]
 ref=np.array([x['kind']=='background' for x in w],dtype=bool)
 if ref.sum()<15:continue
 z=np.array([[float(t[col]) for col in ('x','y','height','gx','gy','east','north')] for t in w])
 z[:,:2]*=3
 z[:,:3]=(z[:,:3]-z[ref,:3].mean(0))/500
 val=z[:,-2:];tgt=~ref
 inside=Delaunay(z[ref,:2]).find_simplex(z[tgt,:2])>=0 if tgt.any() else []
 def estimate(train,test,cols):
  v=val[train]
  if not cols:return np.median(v,axis=0)
  mat=np.column_stack([np.ones(len(z)),z[:,cols]])
  def fit(y):
   o=least_squares(lambda b:mat[train]@b-y,np.zeros(mat.shape[1]),loss='soft_l1',f_scale=.5)
   assert o.success
   return o.x
  return mat[test]@np.column_stack([fit(v[:,0]),fit(v[:,1])])
 for model,cols in [('median',[]),('terrain',[2,3,4]),('position',[0,1]),('combined',[0,1,2,3,4])]:
  base=dict(site=k,pair=pair,model=model)
  err=[]
  for j in np.flatnonzero(ref):
   train=ref&(np.linalg.norm(z[:,:2]-z[j,:2],axis=1)*500>192.01)
   if train.sum()<12:continue
   v=val[j]-estimate(train,j,cols)
   err.append(v)
   held.append(dict(**base,x=w[j]['x'],y=w[j]['y'],training=train.sum(),east=v[0],north=v[1],radial=np.linalg.norm(v),signed=v@axis))
  if len(err)<8:continue
  res=np.array(err)
  rads=np.linalg.norm(res,axis=1)
  s=dict(**base,targets=tgt.sum(),reference=ref.sum(),held=len(err),inside_hull=sum(inside),median_radial=np.median(rads),p90_radial=np.percentile(rads,90),signed_p90=np.percentile(abs(res@axis),90),along_m='',perp_m='')
  if r['quality']=='OK':
   v=val[tgt]-estimate(ref,tgt,cols)
   # Reproduce original component-wise median. No target used in fitting.
   center=np.median(v,axis=0);s.update(along_m=center@axis,perp_m=center[0]*axis[1]-center[1]*axis[0])
   if model=='median':assert abs(s['along_m']-float(r['axis_m']))<1e-5
  out.append(s)
print('summaries',len(out),'predictions',len(held))
save('terrain_models.csv',out);save('spatial_holdouts.csv',held)
