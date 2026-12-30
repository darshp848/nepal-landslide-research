"""Optical endpoint support for signed NISAR edge changes. Mask classes apply to all cells."""
from datetime import date
from pathlib import Path
import csv,sys,json
D=Path(__file__).parent
def read(n):
 with (D/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def write(n,z):
 with (D/(n+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in z for k in r)));w.writeheader();w.writerows(z)
def d(s):return date.fromisoformat(s)
def gap(a,b):return abs((d(a)-d(b)).days)
scene=[]
for name,sensor in [('allscenes','S2'),('hls','L30')]:
 if name=='hls' and '--s2' in sys.argv:continue
 for v in read(name):
  r=dict(id=sensor+'_'+v['date'],date=v['date'],sensor=sensor)
  for k in 'TRC':
   b,s=[float(v[k+'_'+h]) for h in ('bare','snow')]
   r[k+'s']=s;r[k+'b']=b;r[k+'k']=round(s+b,2)
   assert 0<=s<=100 and 0<=b<=100 and s+b<=100.11
  scene.append(r)
def select(date,mode='S2',near='R',loose=False):
 pool=[r for r in scene if (mode=='both' or r['sensor']==mode) and gap(date,r['date'])<=(5 if loose else 3)]
 def known(r):return min(r['Tk'],r[near+'k'])
 def rank(r):return (gap(date,r['date']),-known(r),r['id'])
 pool.sort(key=rank)
 vis=[r for r in pool if known(r)>=80]
 free=[r for r in pool if max(r['Ts'],r[near+'s'])<=(10 if loose else 5) and min(r['Tb'],r[near+'b'])>=(60 if loose else 80)]
 conflict=bool(free) and any(max(r['Ts'],r[near+'s'])>20 for r in pool)
 return (vis[0] if vis else None),(free[0] if free and not conflict else None),conflict
def examine(r,mode='S2',near='R',loose=False):
 start,stop=r['start'],r['end']
 v0,a,c0=select(start,mode,near,loose)
 v1,b,c1=select(stop,mode,near,loose)
 rec={k:r[k] for k in ['chain','track','start','end','days','fixed_mm','near_mm','prior_mm']}
 rec.update(mode=mode,reference=near,loose=int(loose),vis0=v0['id'] if v0 else '',vis1=v1['id'] if v1 else '',both_known=int(bool(v0 and v1)),free0=a['id'] if a else '',free1=b['id'] if b else '',conflict=int(c0 or c1),both_free=int(bool(a and b)))
 if not (v0 and v1):return rec
 diff=lambda v:v['Ts']-v[near+'s']
 # Bounds on actual fractional coverage, treating all optically unknown cells as unconstrained.
 def lower(v):return diff(v)-(100-v[near+'k'])
 def upper(v):return diff(v)+(100-v['Tk'])
 change=diff(v1)-diff(v0)
 rec.update(T0=v0['Ts'],T1=v1['Ts'],ref0=v0[near+'s'],ref1=v1[near+'s'],delta_pp=round(change,2),min_pp=round(lower(v1)-upper(v0),2),max_pp=round(upper(v1)-lower(v0),2))
 return rec
def main():
 edges=read('links');chains=read('chains');dates=sorted(set(v[k] for v in edges for k in ['start','end']))
 matches=[];counts=[]
 for mode in ('S2','L30','both'):
  if mode!='S2' and '--s2' in sys.argv:continue
  for near in ['R','C']:
   for loose in [False,True]:
    a=[examine(v,mode,near,loose) for v in edges];matches.extend(a)
    z=[examine(v,mode,near,loose) for v in chains]
    free=[t for t in dates if select(t,mode,near,loose)[1]]
    spans=[]
    for c in chains:
     y=sorted({r[h] for r in edges if r['chain']==c['chain'] for h in ['start','end'] if r[h] in free})
     if len(y)>1:spans.append((c['chain'],y[0],y[-1]))
    counts.append(dict(mode=mode,reference=near,loose=int(loose),dates=len(dates),usable=sum(select(t,mode,near,loose)[0] is not None for t in dates),free=len(free),clear_dates=' '.join(free),vispairs=sum(r['both_known'] for r in a),barepairs=sum(r['both_free'] for r in a),barechains=sum(v['both_free'] for v in z),subchains=str(spans)))
 write('matches',matches);write('counts',counts)
 for c in counts:print(*c.values())
 for v in matches:
  if v['both_known'] and v['reference']=='R' and v['mode']=='S2' and v['loose']==0:print(*(v[k] for k in ['track','start','end','fixed_mm','near_mm','delta_pp','min_pp','max_pp']))
if __name__=='__main__':main()

