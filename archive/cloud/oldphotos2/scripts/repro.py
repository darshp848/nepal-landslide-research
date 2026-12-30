"""Rerun two first-run cases with the repaired lib.py and compare with the first run's frozen lists and speeds."""
import sys,json,os
import freeze
from measure import *
for s in sys.argv[1:]:
    t=time.time(); o=freeze.build(s); print(s,'frozen',round(time.time()-t),'s',flush=True); a=json.load(open(f'./work/pkt/first_run/frozen/frozen_{s}.json')); b=json.loads(json.dumps(o))
    print(s,'differs in',[k for k in a if a[k]!=b.get(k)],flush=True)
    for w in ('W10','P2'):
        t=time.time(); q=score(run_window(s,w)); json.dump(q,open(f'{CACHE}/res_{s}_{w}.json','w')); print(s,w,{k:(round(v,3) if isinstance(v,float) else v) for k,v in q.items() if k!='speeds'},round(time.time()-t),'s',flush=True)
