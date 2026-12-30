"""Radial profiles of temporally common NISAR cells on June 29 to December 17."""
from pathlib import Path
import csv,sys,math,json
import numpy as np
from scipy.ndimage import distance_transform_edt
D=Path(__file__).resolve().parent
from fixed import arrays
rows=list(csv.DictReader(open(D/'radar.csv')))
results=[]
for k,t in [('P179','048'),('P179','098'),('P523','048'),('P523','098'),('P523','149')]:
 group=[v for v in rows if v['site']==k and v['track']==t and v['why']=='ok' and v['start']>='20260629' and v['end']<='20261217']
 stack=[]
 for v in group:
  f=D.parent/'Lband'/('_'.join(v[h] for h in ('track','start','end','series'))+'.npz')
  gg,m,a,ctrl=arrays(f,k)
  if stack: assert grid==gg
  grid=gg;stack.append(m)
 s=np.sum(stack,axis=0);dist=distance_transform_edt(~a)*80
 for lo,hi in [(-1,0),(0,160),(160,320),(320,480)]:
  mask=(dist>lo)&(dist<=hi)
  live=s[mask&np.isfinite(s)]
  q=lambda v:round(float(np.percentile(live,v)),3) if len(live) else ''
  results.append(dict(site=k,track=t,outer_m=hi,available=len(live),total=mask.sum(),median_mm=q(50),p25=q(25),p75=q(75)))
with open(D/'profile.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)

