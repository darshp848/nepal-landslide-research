"""Rebuild prospective calendar in a fresh directory. Training data and fixed rules only."""
import csv,hashlib,json,statistics as st,datetime as dt
from pathlib import Path
D=Path(__file__).resolve().parent
def read(n):
 with (D/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(n,z):
 with (D/n).open('x',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(z[0]),lineterminator='\n');w.writeheader();w.writerows(z)
def sha(n):return hashlib.sha256((D/n).read_bytes()).hexdigest()
def quant(z,u):
 q=(len(z)-1)*u;i=int(q)
 return z[i]+(q-i)*(z[i+1]-z[i])
tracks=['048','098','149'];anchor=['20261226','20261217','20261221']
p=[.53297,.08677,.47454];k=[1.12372,.88347,1.27993]
def project(x,y):return sum(a*b for a,b in zip(x,y))/sum(a*a for a in x)
def main():
 rows=read('training.csv')
 assert len(rows)==24 and all(r['rad']=='40' and r['wrapped_mm'] for r in rows)
 z=[sorted(float(r['wrapped_mm']) for r in rows if r['track']==t) for t in tracks]
 assert all(len(x)==8 for x in z)
 y=list(map(st.median,z));a=project(p,y);b=project(k,y)
 print('step, snow',a,b)
 par=[];cal=[]
 for t,d,x,coef,snow,m in zip(tracks,anchor,z,p,k,y):
  v=dict(track=t,motion_mm=round(coef*a,6),snow_mm=round(snow*b,6),median_mm=m,zero_mm=0,p10_mm=round(quant(x,.1),5),p90_mm=round(quant(x,.9),5),loo_mae=round(st.mean(abs(v-st.median(x[:i]+x[i+1:])) for i,v in enumerate(x)),6))
  par.append(v);print(v);start=dt.date.fromisoformat(d)
  while start<dt.date(2027,9,30):
   end=start+dt.timedelta(days=12)
   if dt.date(2027,1,1)<=end<=dt.date(2027,9,30):
    cal.append(dict(start_utc=start.isoformat(),end_utc=end.isoformat(),both_future=int(start>dt.date(2026,12,30)),**v))
   start=end
 write('parameters.csv',par);write('predictions.csv',sorted(cal,key=lambda r:r['end_utc']))
 print('pairs',len(cal))
if __name__=='__main__':main()
