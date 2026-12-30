from pathlib import Path
import numpy as np,json,csv
from datetime import date
D=Path(__file__).resolve().parent
sites=json.loads((D.parent/'evidence/sites.json').read_text())
c=list(csv.DictReader(open(D/'radar.csv')))
data=[]
for row in csv.DictReader(open(D/'fixed.csv')):
 if row['period']!='common':continue
 k,t=row['site'],row['track'];j=next(i for i,s in enumerate(sites) if s['patch_id']==k)
 q=[v for v in c if v['track']==t and v['site']==k and v['why']=='ok' and v['start']>='20260629' and v['end']<='20261217']
 coeff=[]
 for v in q:
  with np.load(D.parent/'Lband'/('_'.join(v[h] for h in ('track','start','end','series'))+'.npz')) as z:
   a,b=z['losUnitVectorX'][j],z['losUnitVectorY'][j]
   down=np.cos(np.deg2rad(z['incidenceAngle'][j]))
   assert abs(a*a+b*b+down*down-1)<.001
   days=(date.fromisoformat(v['end'])-date.fromisoformat(v['start'])).days
   coeff.append(np.array([float(v['projection']),down,-a,-b])*days)
 data.append({**row,**dict(zip(['slope_days','down_days','east_days','north_days'],np.round(np.sum(coeff,axis=0),4)))})
with (D/'models.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)

