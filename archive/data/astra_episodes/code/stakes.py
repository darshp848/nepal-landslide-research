from zipfile import ZipFile
import re,csv,collections,statistics as st
import sys,pathlib
z=ZipFile(sys.argv[1])
p=[]
for f in z.namelist():
 if 'day' in f or not f.endswith('.tab'):continue
 meta,t=z.read(f).decode().split('*/')
 t=t.strip().splitlines();head=t[0].split('\t')
 if 'Glac vel h [m/a]' not in head:print(f,head);continue
 for l in t[1:]:
  a=l.split('\t')
  try:v=float(a[head.index('Glac vel h [m/a]')])
  except:continue
  site=a[0] if 'Event' in head and 'GPF' in f else f[9:12]
  id=a[head.index('No' if 'No' in head else 'Line ID')]
  p.append(dict(file=f,site=site,year=int(f[-8:-4]),marker=id,speed=v,doi=re.findall(r'10.1594/PANGAEA.\d+',meta,re.I)[0]))
with open(pathlib.Path(__file__).resolve().parents[1]/'evidence/otztal.csv','w') as w:
 c=csv.DictWriter(w,fieldnames=p[0]);c.writeheader();c.writerows(p)
for site in sorted(set(x['site'] for x in p)):
 print(site,collections.Counter(x['year'] for x in p if x['site']==site))
 for i in sorted(set(x['marker'] for x in p if x['site']==site)):
  z=[x['speed'] for x in p if x['site']==site and x['marker']==i]
  if len(z)>=5 and max(z)>=2*st.median(z):print(i,z)
