"""Freeze: write the case list and like slopes, and hash them with every script, before any case strip height is read."""
from common import *
import pandas as pd, datetime
os.makedirs(RES+'tables',exist_ok=True); S=parts('sites'); K=parts('controls')
ok=[i for i,d in S.items() if d['role']=='case' and d['status']=='ok']; nm={i:f"only {len(K[i]['scar']['controls'])} like slopes exist (50 needed)" for i in ok if len(K[i]['scar']['controls'])<50}
json.dump(dict(measure=sorted(i for i in ok if i not in nm),not_measured=nm,proof=[i for i,d in S.items() if d['role']=='proof' and d['status']=='ok']),open(RES+'tables/frozen_cases.json','w'),indent=1)
rows=[]
for i,d in S.items():
    p=d.get('pair') or {}; rows.append({**{k:d.get(k) for k in('id','role','status','inventory','outline','absent','present','ptype','group','area_m2','length_m','slope','az','z','relief','ice','lon','lat','earlier_failure','n_strips_ok','n_pairs')},**{'pair_'+k:p.get(k) for k in('id1','id2','t1','t2','dt','F','doy','tier','gap','quality')},'source_epsg3413':d.get('src')})
pd.DataFrame(rows).to_csv(RES+'tables/frozen_sites.csv',index=False)
rows=[dict(site=i,set=n,number=j+1,level=c['level'],slope=c['slope'],aspect_grid=c['az'],height_m=c['z'],relief_m=c['relief'],ice_share=c['ice'],polygon_epsg3413=c['poly']) for i,v in K.items() for n,q in v.items() for j,c in enumerate(q['controls'])]
pd.DataFrame(rows).to_csv(RES+'tables/frozen_controls.csv',index=False)
fs=[RES+'PROTOCOL.md']+[RES+'tables/'+x for x in('frozen_cases.json','frozen_sites.csv','frozen_controls.csv')]+sorted(glob.glob(RES+'scripts/*.py'))+[PKT+x for x in('TASK.md','cases.json','catalogue.csv')]
t=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
open(RES+'frozen.txt','w').write(f'Frozen {t}, before any height change was read at a case.\nsha256  file\n'+''.join(f"{sha(f)}  {f.replace(RES,'').replace(PKT,'packet/')}\n" for f in fs))
print(open(RES+'frozen.txt').read()); print(pd.read_csv(RES+'tables/frozen_sites.csv').query("role=='case'").groupby(['status','group'],dropna=False).size()); print(nm)
