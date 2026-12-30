from pathlib import Path
import csv
D=Path(__file__).parent
vis={(r['site'],r['date']):r for r in csv.DictReader((D/'visibility.csv').open()) if r['bright_pct']}
def classify(s,d):
 v=vis.get((s,d))
 if not v:return 'missing'
 if float(v['bright_pct'])>=50:return 'bright'
 if float(v['dark_pct'])>=50:return 'dark'
 return 'other'
rows=[]
for r in csv.DictReader((D/'radar.csv').open()):
 if r['why']!='ok' or r['track'] not in ('048','098'):continue
 a,b=[classify(r['site'],r[x]) for x in ('start','end')]
 cat='missing' if 'missing' in [a,b] else ('bright or dark' if [a,b]!=['other','other'] else 'other')
 rows.append(dict(site=r['site'],track=r['track'],start=r['start'],end=r['end'],first=a,second=b,both=cat,mm=r['plane']))
with (D/'brightness.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for k in ['P179','P523']:
 for t in ['048','098']:
  group=[r for r in rows if r['site']==k and r['track']==t]
  print(k,t,[ (lab,len(z),round(sum(float(r['mm']) for r in z),1)) for lab in ['other','bright or dark','missing'] if (z:=[r for r in group if r['both']==lab])])

