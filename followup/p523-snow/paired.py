"""Shared-grid verification for two primary tracks. Standard library."""
from pathlib import Path
import csv,statistics as st,math
D=Path(__file__).resolve().parent
def read(n):
 with (D/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def calc(cut):
 def load(t):
  return {(int(r['i']),int(r['j'])):{k:float(v) for k,v in r.items()} for r in read('cells') if r['track']==t and (not cut or (min(float(r['bare0']),float(r['bare1']))>=cut and max(float(r['snow0']),float(r['snow1']))<=.05))}
 a,b=load('048'),load('098')
 common=sorted(a.keys()&b.keys())
 assert all(a[q]['height']==b[q]['height'] and a[q]['dist']==b[q]['dist'] for q in common)
 ring=[q for q in common if a[q]['dist']>160]
 target=[q for q in common if a[q]['dist']==0]
 def residual(z,q,controls):return round(z[q]['relative_mm']-st.median(z[u]['relative_mm'] for u in controls),4)
 records=[]
 for q in target:
  u=a[q];c=[k for k in ring if abs(u['height']-a[k]['height'])<=75 and abs(u['slope']-a[k]['slope'])<=10 and abs((u['aspect']-a[k]['aspect']+180)%360-180)<=35]
  r=dict(cut=cut,i=q[0],j=q[1],nr=len(ring),nm=len(c))
  for tag,z in zip(('048','098'),(a,b)):
   r['near'+tag]=residual(z,q,ring)
   r['paired'+tag]=residual(z,q,c) if len(c)>=3 else ''
  records.append(r)
 def ranks(z):return [sum(v<t for v in z)+.5*sum(v==t for v in z) for t in z]
 for k in ['near','paired']:
  data=[r for r in records if r[k+'048']!='']
  x,y=[[r[k+t] for r in data] for t in ('048','098')]
  print(cut,k,len(data),len(ring),st.median(x),st.median(y),sum(min(v,w)>0 for v,w in zip(x,y)),round(st.correlation(ranks(x),ranks(y)),3),round(st.correlation(x,y),3))
 return records
out=[r for c in [0,.6,.8,.95,1.] for r in calc(c)]
with (D/'paired.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
