"""List every LiCSAR frame with its footprint polygon (max 6 parallel requests)."""
import re,json,time,sys,requests
from concurrent.futures import ThreadPoolExecutor
B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'; S=requests.Session()
def get(u,n=4):
    for i in range(n):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==404: return None
            r.raise_for_status(); return r.text
        except Exception as e: time.sleep(2*(i+1))
    return 'ERR'
with ThreadPoolExecutor(6) as ex:
    L=list(ex.map(lambda t:(t,get(f'{B}/{t}/')),range(1,176)))
fr=[f for t,x in L if x for f in sorted(set(re.findall(r'href="(\d{3}[AD]_\d+_\d+)/?"',x)))]
print('tracks',sum(bool(x) for t,x in L),'errors',[t for t,x in L if x=='ERR'],'frames',len(fr),flush=True)
def poly(f):
    t=get(f'{B}/{int(f[:3])}/{f}/metadata/{f}-poly.txt')
    if not t or t=='ERR': return f,t
    try: return f,[[float(v) for v in l.split()] for l in t.strip().splitlines() if len(l.split())==2]
    except ValueError: return f,None
with ThreadPoolExecutor(6) as ex: P=dict(ex.map(poly,fr))
json.dump(P,open(sys.argv[1],'w')); print('with polygon',sum(isinstance(v,list) for v in P.values()),'missing',sum(not isinstance(v,list) for v in P.values()))
