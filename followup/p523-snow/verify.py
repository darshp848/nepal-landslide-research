"""Run with Python 3.11+ on the tables, offline. Rebuild matching and projection comparisons."""
import csv,math,statistics as st
from pathlib import Path
D=Path(__file__).resolve().parent
def read(n):
 with (D/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(n,z):
 with (D/(n+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
def near(a,b):assert abs(float(a)-float(b))<.00021,(a,b)
def dry(i):
 r=math.radians(i)
 return 5*(math.sqrt(1+.0016*200+1.8e-9*200**3-math.sin(r)**2)-math.cos(r))
assert len(read('allscenes'))+len(read('allscenes_1'))==96 and len(read('hls'))==48
assert len(read('links'))==48 and len(read('chains'))==11
visible=[r for r in read('matches') if r['mode']=='both' and r['reference']=='R' and r['loose']=='0']
assert sum(int(r['both_free']) for r in visible)==0
seen=[r for r in visible if int(r['both_known'])]
assert len(seen)==8 and all(float(r['min_pp'])<0<float(r['max_pp']) for r in seen)
tr=read('trios')
scores={(int(r['dx']),int(r['dy'])): [float(r[k]) for k in ('m048','m098','m149')] for r in tr}
center=scores.pop((0,0))
assert len(scores)==23 and all(y>0 for x,y in scores)
assert sum(min(z)>0 for z in scores.values())==6
for f in [min,st.median]:assert f(center)>max(map(f,scores.values()))
def med(z):return st.median(x['relative_mm'] for x in z)
def match(row):
 track=row['track'];cut=float(row['cut'])
 data=[{k:float(v) for k,v in r.items()} for r in read('cells') if r['track']==track]
 data=[x for x in data if min(x['bare0'],x['bare1'])>=cut and max(x['snow0'],x['snow1'])<=.05]
 t=[x for x in data if not x['dist']];b=[x for x in data if 160<x['dist']<=480]
 near(med(t)-med(b),row['near_mm'])
 for dz,ds,da in [(50,8,25),(75,10,35),(100,15,45),(150,20,60)]:
  z=[];keep=[];used=set()
  for a in t:
   others=[x for x in b if abs(x['height']-a['height'])<=dz and abs(x['slope']-a['slope'])<=ds and abs((x['aspect']-a['aspect']+180)%360-180)<=da]
   if len(others)<3:continue
   used.update((x['i'],x['j']) for x in others)
   keep.append(a);z.append(a['relative_mm']-med(others))
  if dz==75:
   assert len(z)==int(row['nm']) and len(used)==int(row['unique_ctrl'])
   near(st.median(z),row['matched_mm'])
  yield dict(track=track,cut=cut,height_m=dz,slope_deg=ds,aspect_deg=da,n=len(keep),used=len(used),near_same_mm=round(med(keep)-med(b),4) if z else '',matched_mm=round(st.median(z),4) if z else '',n_positive=sum(v>0 for v in z))
rows=read('terrain')
z=[v for row in rows for v in match(row)]
write('sensitivity',z)
for v in z:
 if v['cut']==.8:print(*v.values())
fit=[];pred=[]
for r in rows:
 if r['cut']!='0.8':continue
 i=float(r['inc_deg']);d=int(r['days']);p=float(r['proj']);k=dry(i);m=float(r['near_mm'])
 pred.append(dict(track=r['track'],days=d,proj=p,prior_mm=round(29.592*d*p/365.25,4),near_mm=m,implied_slide_mm=round(m/p,3),dry_swe_mm=round(m/k,3),depth_cm=round(m/k/2,3),matched_mm=r['matched_mm'],matched_swe_mm=round(float(r['matched_mm'])/k,3)))
write('projection',pred)
for target in ['near_mm','matched_mm']:
 y=[float(r[target]) for r in pred]
 for name,x in [('downslope',[r['days']*r['proj'] for r in pred]),('vertical',[int(r['days'])*math.cos(math.radians(float(r['inc_deg']))) for r in rows if r['cut']=='0.8']),('dry',[dry(float(r['inc_deg'])) for r in rows if r['cut']=='0.8']),('constant',[1,1,1])]:
  pp=[x[j]*sum(a*b for i,(a,b) in enumerate(zip(x,y)) if i!=j)/sum(a*a for i,a in enumerate(x) if i!=j) for j in range(3)]
  fit.append(dict(input=target,model=name,rms=round(math.sqrt(st.mean((a-b)**2 for a,b in zip(pp,y))),4),**{'pred_'+r['track']:round(v,4) for r,v in zip(pred,pp)}))
write('fits',fit);print('All checks passed')
