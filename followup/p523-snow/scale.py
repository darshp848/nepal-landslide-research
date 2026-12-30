"""Conditional dry-snow scale, equations 1,2 of https://tc.copernicus.org/articles/18/575/2024/ .
The equivalent is a differential change; no snow mass is measured."""
import csv,math
from pathlib import Path
D=Path(__file__).resolve().parent
def K(inc,rho):
 t=math.radians(inc)
 eps=1+1.6e-3*rho+1.8e-9*rho**3
 return (math.sqrt(eps-math.sin(t)**2)-math.cos(t))*1000/rho
def read(name):return list(csv.DictReader(open(D/name)))
rows=read('equiv.csv')
for r,v in zip(read('chains.csv'),rows,strict=True):
 assert v['chain']==r['chain']
 inc=float(r['inc_deg']);k=K(inc,200)
 y=float(r['fixed_mm']);a=float(r['near_mm']);p=float(r['prior_mm'])
 sensitivity=[y/K(theta,rho) for theta in (inc,30,45,60) for rho in (100,200,300)]
 for h,x in dict(K=k,fixed_mm=y,near_mm=a,fixed_swe=y/k,depth_cm=y/k/2,min_swe=min(sensitivity),max_swe=max(sensitivity),near_swe=a/k,fixed_res_mm=y-p,near_res_mm=a-p,fixed_res_swe=(y-p)/k,near_res_swe=(a-p)/k).items():
  assert abs(float(v[h])-x)<.0051,(h,x,v[h])
print('11 rows, conditional equivalents match to rounding')

