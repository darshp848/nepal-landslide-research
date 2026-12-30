"""More archive pairs for the pair-length test. Uses fc_download.one unchanged: 3 readers, any 403/429 stops everything."""
import sys,json,time; sys.path.insert(0,'./work/fc/code'); import numpy as np,fc_download as d
from concurrent.futures import ThreadPoolExecutor
W=json.load(open(d.P+'pt/vl/want.json'))
def safe(a):
    for n in range(3):
        try: return d.one(a)
        except Exception as e:
            if '403' in str(e) or '429' in str(e): d.STOP.set(); open(d.P+'REFUSED.txt','a').write(str(a[:2])+str(e)[:200]); return -9
            time.sleep(5)
    return 0
for f in W:
    ref=np.load(d.P+f'geom/{f}.npz')['ref'].tolist(); t=time.time()
    with ThreadPoolExecutor(3) as ex: r=list(ex.map(safe,[(f,p,ref) for p in W[f]]))
    print(f,len(r),'got',r.count(1),'missing',r.count(0),'not tried',r.count(-9),round(time.time()-t),'s',flush=True)
    if d.STOP.is_set(): print('REFUSED, stopped',flush=True); break
print('END',flush=True)
