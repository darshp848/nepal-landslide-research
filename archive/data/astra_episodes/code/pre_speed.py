from datetime import date,timedelta
from statistics import median
def speeds(raw):
 x={date.fromisoformat(r['date']):[float(r[c]) if r[c] else None for c in ['crack_1','crack_2']] for r in raw}
 v={}
 for d,b in x.items():
  # Need complete weeks on both instruments.
  if any(None in x.get(d-timedelta(days=j),[None]) for j in range(8)):continue
  a=x[d-timedelta(days=7)]
  v[d]=[(q-p)/7 for p,q in zip(a,b)]
 months={}
 for d,b in v.items():months.setdefault((d.year,d.month),[]).append(b)
 out={}
 for d,b in v.items():
  if d<date(2005,6,1):continue
  refs=[months.get((y,d.month),[]) for y in range(d.year-3,d.year)]
  yrs=[z for z in refs if len(z)>=14]
  if len(yrs)<2:continue
  norm=[median(median(a[j] for a in z) for z in yrs) for j in [0,1]]
  if min(norm)<=0:continue
  out[d]=(b,norm,min(q/p for q,p in zip(b,norm)))
 return out
def events(v,threshold=3):
 runs=[]
 for d,(b,n,r) in sorted(v.items()):
  if r+1e-9<threshold:continue
  if not runs or (d-runs[-1][-1]).days>7 or any(d-timedelta(days=i) not in v for i in range((d-runs[-1][-1]).days)):runs.append([])
  runs[-1].append(d)
 for run in runs:
  a,b=run[0],run[-1]
  p=max(run,key=lambda d:v[d][0][1])
  future=[v.get(b+timedelta(days=i)) for i in range(1,15)]
  down=any(z and all(q<threshold*w for q,w in zip(z[0],z[1])) and z[0][1]<v[p][0][1] for z in future)
  yield a,b,p,v[p][0][1],v[p][1][1],down
