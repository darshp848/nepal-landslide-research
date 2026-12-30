import requests,re,json,time,sys
from concurrent.futures import ThreadPoolExecutor
B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/'
S=requests.Session()
def get(u,n=4):
    for k in range(n):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==404: return ''
            if r.ok: return r.text
        except Exception as e: pass
        time.sleep(2*2**k)
    return None
def tr(t): 
    h=get(f'{B}{t}/'); return t,(sorted(set(re.findall(r'(\d{3}[AD]_\d{5}_\d{6})/',h))) if h else h)
if __name__=="__main__":
  with ThreadPoolExecutor(6) as ex: F=dict(ex.map(tr,range(1,176)))
  json.dump(F,open('cache/frames.json','w'))
  print(sum(len(v) for v in F.values() if v),[t for t,v in F.items() if v is None])
