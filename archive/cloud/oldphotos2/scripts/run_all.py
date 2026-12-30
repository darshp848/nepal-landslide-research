"""Run the frozen measurement: Langtang four periods, then the ten years before every other failure, then the older periods."""
from measure import *
import glob
def go(s,w):
    p=f'{CACHE}/res_{s}_{w}.json'
    if not os.path.exists(p):
        r=run_window(s,w); q=None
        if r is not None:
            q=score(r); 
            if q: q['by_sensor']={x:(lambda y:None if y is None else {k:y[k] for k in ('v','lo','hi','like_p95','like_median','percentile','smallest_visible','like_n','pairs','mean_years','stable_sd')})(score(r,sel=r['sensor']==x)) for x in np.unique(r['sensor'])}
        json.dump(q,open(p,'w'))
        for f in glob.glob(f'{CACHE}/img/{s}/*_ln*.npy'): os.remove(f)
    q=json.load(open(p)); print(s,w,None if q is None else {k:(round(v,3) if isinstance(v,float) else v) for k,v in q.items() if k not in('speeds','by_sensor')},flush=True)
    if q: print('    ',{k:(v and (round(v['v'],2),'p95',round(v['like_p95'],2),'pct',round(v['percentile']) if v['percentile']==v['percentile'] else None)) for k,v in q['by_sensor'].items()},flush=True)
O=[s for s in ['xinmo_2017','baige_2018','karrat_2017','dickson_2023','tracyarm_2025','villa_2017','ecstall_2022','lamplugh_2022','iliamna_2023','hitardalur_2018','mataian_2025','blatten_2025','elliot_2020','sedongpu_2021','peters_2023']]
for w in ('P1','P2','P3','P4'): go('langtang_2026',w)
for s in O: go(s,'W10')
for w in ('P2','P1'):
    for s in O: go(s,w)
