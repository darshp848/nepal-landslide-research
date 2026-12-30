"""Conditional transfer of P523 motion to independent radar. No phase-cycle search or velocity fit."""
import math,statistics as st
from score import read,write,verify,D
from freeze import project,p
from datetime import date
verify()
def wrap(x):return (x+13.875)%27.75-13.875
step=project(p,[float(r['median_mm']) for r in read('parameters.csv')])
def proj(e,n,u,az=25.1,sl=34.5023):
 a=math.radians(az);s=math.radians(sl)
 return u*math.sin(s)-math.cos(s)*(e*math.sin(a)+n*math.cos(a))
frames={'085A':(-.606999,-.112334,.786723),'019D':(.599133,-.111356,.792868)}
pred=[]
for t,g in frames.items():
 assert abs(sum(q*q for q in g)-1)<.001
 a=step*proj(*g)
 pred.append(dict(frame=t,E=g[0],N=g[1],U=g[2],coefficient=round(proj(*g),6),range_mm=round(a,5),wrapped_mm=round(wrap(a),5)))
 print(pred[-1])
write('s1_expectations.csv',pred)
vals={v['track']:v for v in read('parameters.csv')}
r=[]
for a in read('replay.csv'):
 if a['status']!='ok':continue
 v=vals[a['track']]
 r.append(dict(track=a['track'],start=a['start'],end=a['end'],measured=a['mm'],**{n:round(abs(float(v[n+'_mm'])-float(a['mm'])),4) for n in ['motion','median','snow','zero']}))
write('replay_errors.csv',r)
for m in ['motion','median','snow','zero']:print(m,st.mean(q[m] for q in r))
if (D/'s1_pairs.csv').exists():
 x=read('s1_pairs.csv');out=[]
 assert len(x)==len(set((r['frame'],r['pair']) for r in x))
 for row in pred:
  t=row['frame'];rows=[v for v in x if v['frame'].startswith(t)]
  assert all((date.fromisoformat(v['pair'][9:])-date.fromisoformat(v['pair'][:8])).days==12 for v in rows)
  for k in ['point_mm','area_mm']:
   w=[v for v in rows if v[k] not in ['','nan','NA','None']]
   if k=='point_mm':assert all(float(v['coh'])>=.29999 and float(v['R'])>=.49999 and int(v['nref'])>=20 for v in w)
   a=[float(v[k]) for v in w]
   assert all(abs(m)<=13.8751 for m in a)
   med=lambda z:round(st.median(z),4) if z else ''
   out.append(dict(frame=t,aperture=k,attempts=len(rows),valid=len(w),median=med(a),predicted=row['wrapped_mm'],median_abs_motion=med([abs(wrap(q-row['wrapped_mm'])) for q in a]),median_abs_zero=med(list(map(abs,a))),flipped_sign_motion=med([abs(wrap(q+row['wrapped_mm'])) for q in a])))
   print(out[-1])
 write('s1_summary.csv',out)
