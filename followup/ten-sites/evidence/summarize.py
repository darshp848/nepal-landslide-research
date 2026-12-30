"""Arithmetic checks on small scalar edge summaries following protocol.txt."""
import csv,datetime as dt,math,statistics as st,collections,pathlib
R=pathlib.Path(__file__).resolve().parent
def read(p):
 with open(p,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,rows):
 with (R/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
  w.writeheader();w.writerows(rows)
def date(s):return dt.datetime.strptime(s,'%Y%m%d').date()
rates={'P179': 3.4108, 'P250': 1.1905, 'P269': 3.9209, 'P427': 2.9918, 'P468': 3.3486, 'P498': 2.2478, 'P523': 2.9592, 'P563': 3.2235, 'P602': 3.0978, 'P640': 2.0635}
def quant(v):
 x=sorted(map(abs,v));p=.9*(len(x)-1);i=int(p)
 return x[i]+(p-i)*(x[math.ceil(p)]-x[i])
def summarize(track,site,group,name):
 q=sorted([x for x in group if x['why']=='ok'],key=lambda x:x['start'])
 out=dict(site=site,track=track,group=name,prior_cm_y=rates[site],listed=len(group),usable=len(q),days=0,chain=0,status='coverage')
 if not q:return out
 days=0;prev='';chain=longest=0;expected=0
 for x in q:
  assert x['start']>=prev and x['end']>x['start']
  n=(date(x['end'])-date(x['start'])).days
  days+=n;chain=(chain if x['start']==prev else 0)+n
  longest=max(chain,longest);prev=x['end']
  expected+=rates[site]*10*n/365.25*float(x['projection'])
 def total(k):return sum(float(x[k]) for x in q) if all(x[k] for x in q) else None
 def checks(k,n):return [v for i in range(n) if (v:=total(f'{k}{i}'))!=None]
 ctrl=checks('c',8); shifts=checks('s',4);plane=total('plane');ring=total('ring')
 p90=quant(ctrl) if len(ctrl)>=4 else None
 geo=st.median(float(x['projection']) for x in q)
 out.update(days=days,chain=longest,start=q[0]['start'],end=q[-1]['end'],projected_fraction=round(geo,4),
            predicted_mm=round(expected,3),plane_mm=round(plane,3),median_mm=round(ring,3),uncorrected_ring_mm=round(total('raw'),3),
            controls=len(ctrl),reference90_mm=round(p90,3) if p90 is not None else '',shifts=len(shifts),
            shift_min_mm=round(min(shifts),3) if shifts else '',shift_max_mm=round(max(shifts),3) if shifts else '')
 failures=[]
 if len(q)<8 or days<120:failures.append('coverage')
 if abs(geo)<.2:failures.append('geometry')
 if len(ctrl)<4:failures.append('controls')
 if len(shifts)<4:failures.append('shift coverage')
 if failures:out['status']='insufficient'
 else:
  if p90>=abs(expected):failures.append('resolution')
  if plane*expected<=0 or ring*expected<=0:failures.append('direction')
  if abs(plane-expected)>p90:failures.append('size')
  if any(v*expected<=0 for v in shifts):failures.append('position')
  out['status']='disagrees or noisy' if failures else 'passes'
 out['limits']=', '.join(failures)
 return out
def main():
 rows=[];summ=[];groups=collections.defaultdict(list)
 for x in read(R/'nisar_edges.csv'):
  rows.append(x)
  groups[x['track'],x['site']].append(x)
 for (tr,k),z in sorted(groups.items(),key=lambda i:i[0][::-1]):
  for name in ('combined','P only','P05036','P05023','X05026'):
   h=[r for r in z if name=='combined' or name=='P only' and r['series'].startswith('P') or name==r['series']]
   if h:summ.append(summarize(tr,k,h,name))
 write('recomputed_summary.csv',summ)
 print('total site-pairs',len(rows),'usable',sum(r['why']=='ok' for r in rows))
 print('track counts',collections.Counter(r['track'] for r in rows))
 print('combined',collections.Counter(r['status'] for r in summ if r['group']=='combined'))
 print('usable sites',len(set(r['site'] for r in rows if r['why']=='ok')))
 if len(summ)>0:print('most coverage',max(r['days'] for r in summ))
if __name__=='__main__':
 assert abs(quant([1,2,3,4,5])-4.6)<1e-6
 main()
