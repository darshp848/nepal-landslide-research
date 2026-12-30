"""Measure the frozen oldphotos2 cases with the first run's measure.py. usage: measure_new.py SITE, with OP_CACHE the site's own folder"""
import sys,json,os,shutil,glob,time,traceback
import numpy as np
from new_cases import *
import measure
from measure import *
S2C={}
def refetch(s):
    """bring back the frozen images if the disk was cleared; exactly the scenes named in the frozen file"""
    F=load(s); bn=(F['cx']-F['half'],F['cy']-F['half'],F['cx']+F['half'],F['cy']+F['half']); al={(k.split('|')[1],i['date']):i for k,v in F['windows'].items() for h in v for i in h}
    for q in {a for a,_ in al}:
        pk=[]
        for (a,d),i in al.items():
            if a!=q: continue
            it=i['id']
            if q=='S2': g=shapely.centroid(sites.GEOM[s]); L={x['id']:x for x in s2_list(g.x,g.y)}; it=L[it]
            pk.append(dict(item=it,date=d))
        r=fetch(s,q,pk,bn,F['epsg']); assert all(x is not None for x in r),(s,q,'image missing')
def go(s):
    for w in ('W10','P2'):
        p=f'{CACHE}/res_{s}_{w}.json'
        if os.path.exists(p): continue
        if not os.path.isdir(f'{CACHE}/img/{s}') : refetch(s)
        r=run_window(s,w); q=None
        if r is not None:
            q=score(r)
            if q: q['by_sensor']={x:(lambda y:None if y is None else {k:y[k] for k in ('v','lo','hi','like_p95','like_median','percentile','smallest_visible','like_n','pairs','mean_years','stable_sd')})(score(r,sel=r['sensor']==x)) for x in np.unique(r['sensor'])}
        json.dump(q,open(p,'w')); print(s,w,'done',None if q is None else 'measured',time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:
        try: refetch(s); go(s); shutil.rmtree(f'{CACHE}/img/{s}',ignore_errors=True)
        except Exception as e: print(s,'FAILED',repr(e)[:300],flush=True); traceback.print_exc()
