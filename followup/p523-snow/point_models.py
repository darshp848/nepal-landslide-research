"""Offline checks on signed radar medians. All positions fixed, no fitting of terrain angles."""
from pathlib import Path
from statistics import median,mean
from math import cos,sin,radians,sqrt
from datetime import date
import csv
D=Path(__file__).resolve().parent
def read(f):return list(csv.DictReader((D/(f+'.csv')).open()))
def write(n,z):
 with (D/(n+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
data=read('hot_check')
tracks=['048','098','149']
geo=[r for r in read('terrain') if r['cut']=='0.8']
assert [r['track'] for r in geo]==tracks
def med(z,k):
 a=[float(r[k])*12/int(r['days']) for r in z if r[k]!='']
 return round(median(a),6) if a else ''
summary=[];group={}
for t in tracks:
 z=[r for r in data if r['track']==t and r['search']=='0']
 q=[r for r in z if '20260629'<=r['start'] and r['end']<='20261217' and r['days']=='12']
 group[t]=[r for r in q if r['hot']]
 for tag,rr in [('nonsearch',z),('common12',q),('coh60',[r for r in q if float(r['coh'])>=.6])]:
  good=[r for r in rr if r['hot']]
  v=dict(track=t,subset=tag,N=len(rr),valid=len(good),positive=sum(float(r['hot'])>0 for r in good),top3=sum(int(r['rank'])<=3 for r in good),nmatch=sum(bool(r['matched']) for r in good),**{k:med(good,k) for k in ['hot','matched','vs_slope','area','far','raw','slope']})
  summary.append(v);print(*v.values())
write('hot_stats',summary)
def pr(az,sl):
 a,s=radians(az),radians(sl)
 d=[cos(s)*sin(a),cos(s)*cos(a),-sin(s)]
 p=[]
 for g in geo:
  e,n,u=float(g['east']),float(g['north']),cos(radians(float(g['inc_deg'])))
  assert abs(e*e+n*n+u*u-1)<.001
  v=-sum(q*w for q,w in zip(d,[e,n,u]))
  assert abs(v-(u*sin(s)-cos(s)*(e*sin(a)+n*cos(a))))<1e-8
  p.append(v)
 return p
assert max(abs(float(g['proj'])-v) for g,v in zip(geo,pr(10,30.1)))<.001
models={'dry':[.9148,.97884,1.038],'constant':[1,1,1],'vertical':[cos(radians(float(g['inc_deg']))) for g in geo],'patch':pr(10,30.1),'grid':pr(25.1,34.5023)}
for r in read('local_slope'):models['local'+r['radius']]=pr(float(r['azimuth']),float(r['slp']))
fits=[]
for key in ('hot','matched','vs_slope','area','far','raw'):
 y=[float(r[key]) for r in summary if r['subset']=='common12']
 for name,x in models.items():
  def fit(skip=-1):return sum(a*b for j,(a,b) in enumerate(zip(x,y)) if j!=skip)/sum(a*a for j,a in enumerate(x) if j!=skip)
  pred=[a*fit(j) for j,a in enumerate(x)]
  k=fit()
  rnd=lambda v:round(v,5)
  v=dict(measure=key,model=name,**{'p'+t:rnd(a) for t,a in zip(tracks,x)},scale=rnd(k),rmse=rnd(sqrt(mean((a*k-b)**2 for a,b in zip(x,y)))),**{'predict'+t:rnd(a) for t,a in zip(tracks,pred)},heldout_rms=rnd(sqrt(mean((a-b)**2 for a,b in zip(pred,y)))))
  fits.append(v)
  if key=='hot':print(*v.values())
write('hot_models',fits)
pairs=[]
for t in ['048','149']:
 for r in group[t]:
  for b in group['098']:
   gap=(date.fromisoformat(b['start'])-date.fromisoformat(r['start'])).days
   if abs(gap)>5:continue
   pairs.append(dict(desc=t,start=r['start'],asc_start=b['start'],lag=gap,desc_mm=r['hot'],asc_mm=b['hot'],difference=round(float(r['hot'])-float(b['hot']),4)))
print('pairs',len(pairs));write('close_pairs',pairs)
chains=[]
for c in read('chains'):
 r=[v for v in data if v['chain']==c['chain']]
 good=[v for v in r if v['hot']]
 chains.append(dict(chain=c['chain'],track=c['track'],start=c['start'],end=c['end'],n=len(r),valid=len(good),sum_mm=round(sum(float(v['hot']) for v in good),3) if len(r)==len(good) else '',med12=med(good,'hot')))
write('hot_chains',chains)
# Local incidence sensitivity. Assume the same plane normal for target and reference.
# This is illustrative, with no model for varying snow depth, moisture or phase-center changes.
loc=[]
for name,az,sl in [('grid',25.1,34.5023)]+[('local'+r['radius'],float(r['azimuth']),float(r['slp'])) for r in read('local_slope')]:
 a,s=radians(az),radians(sl)
 kv=[]
 for g in geo:
  dot=cos(radians(float(g['inc_deg'])))*cos(s)+sin(s)*(float(g['east'])*sin(a)+float(g['north'])*cos(a))
  assert 0<dot<=1
  kv.append(5*(sqrt(.3344+dot**2)-dot))
 y=[float(r['hot']) for r in summary if r['subset']=='common12']
 pp=[x*sum(b*q for j,(b,q) in enumerate(zip(y,kv)) if j!=i)/sum(q*q for j,q in enumerate(kv) if j!=i) for i,x in enumerate(kv)]
 loc.append(dict(basis=name,**{'K'+t:round(v,5) for t,v in zip(tracks,kv)},heldout_rms=round(sqrt(mean((a-b)**2 for a,b in zip(pp,y))),4)))
write('local_snow',loc)
