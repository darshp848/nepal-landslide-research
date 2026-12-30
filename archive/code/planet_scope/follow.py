"""Select additional pairs with no acquisition date shared with primary, plus context-only coverage."""
from pathlib import Path
import csv
D=Path('data/planet/regional')
R=D/'follow';R.mkdir(exist_ok=True)
def read(tag):return {r['patch']:r for r in csv.DictReader((D/(tag+'.csv')).open()) if r['kind']=='flagged'}
a,b,c,d=map(read,['selection','repeat','secondary','context'])
out=[]
for k,x in a.items():
 if x['old']:
  if not b[k]['old']:continue
  assert x['old'][:8]!=b[k]['old'][:8] and x['new'][:8]!=b[k]['new'][:8]
  z=b[k];z['tier']='repeat'
 else:
  z=c[k] if c[k]['old'] else d[k]
  z['tier']='context'
 out.append(z)
with (R/'selection.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print(len(out))
