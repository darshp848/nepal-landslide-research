"""Robust calibration with spatial exclusion. Only background used for fitting."""
import csv,sys,numpy as np
from scipy.optimize import least_squares
from scipy.spatial import Delaunay
from pathlib import Path
year=sys.argv[1]
rows=[r for r in csv.DictReader(open('terrain_input.csv')) if r['start'].startswith(year)]
a=np.array([[float(r[k]) for k in ['x','y','height','gx','gy','east','north']] for r in rows])
a[:,:3]=(a[:,:3]-[355630,3129901,5000])/1000
c=np.array([r['kind']=='control' for r in rows]);target=~c
assert (c.sum(),target.sum())==((46,4) if year=='2026' else (70,3))
print('target in xy hull',sum(Delaunay(a[c,:2]).find_simplex(a[target,:2])>=0))
def pred(train,test,cols):
 z=a[train,-2:]
 if not cols:return np.median(z,axis=0)
 x=np.column_stack([np.ones(len(a)),a[:,cols]])
 assert np.linalg.matrix_rank(x[train])==len(cols)+1
 def fit(v):
  opt=least_squares(lambda b:x[train]@b-v,np.zeros(x.shape[1]),loss='soft_l1',f_scale=.5)
  assert opt.success
  return opt.x
 return x[test]@np.column_stack([fit(z[:,0]),fit(z[:,1])])
out=[];raw=[]
for model,cols in [('median',[]),('xy',[0,1]),('elevation',[2]),('terrain',[2,3,4]),('xy_terrain',[0,1,2,3,4])]:
 v=a[target,-2:]-pred(c,target,cols)
 m=np.median(v,axis=0)
 held=[]
 for i in np.flatnonzero(c):
  train=c&(np.linalg.norm(a[:,:2]-a[i,:2],axis=1)>.35)
  e=a[i,-2:]-pred(train,i,cols)
  held.append(e)
  raw.append(dict(model=model,x=rows[i]['x'],y=rows[i]['y'],east=e[0],north=e[1],training=train.sum()))
 e=np.array(held);rad=np.linalg.norm(e,axis=1)
 out.append(dict(year=year,model=model,east=m[0],north=m[1],median_radial=np.median(rad),median_abs_east=np.median(abs(e[:,0])),p95_abs_east=np.percentile(abs(e[:,0]),95),p95_radial=np.percentile(rad,95),west_count=(e[:,0]<=m[0]).sum(),n=len(e),targets=len(v),xmin=v[:,0].min(),xmax=v[:,0].max()))
for fn,rr in [('terrain',out),('holdouts',raw)]:
 with open(fn+year+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
print('finished',year)
