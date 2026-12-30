from pathlib import Path
import csv,hashlib,re,datetime as dt
from collections import Counter
log={x['key']:x['url'] for x in csv.DictReader(open('sources.csv'))}
def write(p,r):
 with open(p,'w') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys());w.writeheader();w.writerows(r)
names='Gámanjunni|Jettan|Indre Nordnes|Mannen|Åknes|Hegguraksla|Joasetbergi|Tussafoten|Stiksmoen|Skutshorn|Periodisk overvåkede objekt'
r=[]
for j in range(105):
 d=dt.date(2024,1,1)+dt.timedelta(weeks=j);k='w'+d.strftime('%g%V')
 t=open('work/'+k+'.txt').read().replace('\f','\n');p=re.split('(?m)^('+names+') *\n',t)
 assert re.search(r"UKE 0?"+str(d.isocalendar().week)+".{0,4}"+str(d.isocalendar().year),t,re.I)
 assert len(p)==23
 for n,s in zip(p[1::2],p[2::2]):
  i=names.split('|').index(n)
  if i==10:continue
  sen=['GJ-GPS-8','JT-GPS-3','GPS-IN4','MN-GPS-3','AK-GPS-4','HE-EXT-5','JO-EXT-3','TU-GPS-3','GPS2','GPS2'][i]
  m=re.search('(?m)^ *'+sen+r' \(mm\) +(.+)$',s)
  val=''
  if m and len(m.group().rstrip())>68 and re.fullmatch('-?[0-9]+[.,]?[0-9]*',m[1].split()[-1]):val=m[1].split()[-1].replace(',','.')
  r.append(dict(slope_id='NO'+str(i),week=d.strftime('%G-W%V'),site=n,source=log[k],instrument=sen,last_month_mm=val,heading_and_layout_check='yes' if 'Sist måned' in s else 'check'))
write('evidence/weeks.csv',r)
print(Counter(x['site'] for x in r if not x['last_month_mm']),Counter(x['site'] for x in r if x['heading_and_layout_check']=='check'))
