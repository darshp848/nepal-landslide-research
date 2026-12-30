"""Read a 41 x 36 km window of unw + cc of every indexed LiCSAR pair by HTTP range request. Max 6 parallel per host."""
import os,json,pickle,sys,time
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_CONNECTTIMEOUT='20',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',CPL_VSIL_CURL_CACHE_SIZE='64000000')
if os.path.exists('/root/.ccr/ca-bundle.crt'): os.environ['CURL_CA_BUNDLE']='/root/.ccr/ca-bundle.crt'
import numpy as np, rasterio
from rasterio.windows import Window
from concurrent.futures import ThreadPoolExecutor
CA,host=sys.argv[1:3]
meta=pickle.load(open(CA+'/meta.pkl','rb')); idx=json.load(open(CA+'/index.json'))
jobs=[]
for f in idx:
    os.makedirs(f'{CA}/ifg/{f}',exist_ok=True)
    for p,v in idx[f].items():
        if v['unw'] and v['cc'] and host in v['unw'] and not os.path.exists(f'{CA}/ifg/{f}/{p}.npz'): jobs.append((f,p,v))
print(host,len(jobs),flush=True); t0=time.time(); n=[0,0]
def rd(u,win):
    for i in range(4):
        try:
            with rasterio.open('/vsicurl/'+u.replace('data.ceda','dap.ceda')) as d:
                return d.read(1,window=Window(*win),boundless=True,fill_value=0),d.shape
        except Exception as e: err=e; time.sleep(3*(i+1))
    raise err
def job(j):
    f,p,v=j; m=meta[f]
    try:
        u,s=rd(v['unw'],m['win']); c,s2=rd(v['cc'],m['win'])
        if tuple(s)!=tuple(m['shape']): raise ValueError(f'shape {s} vs {m["shape"]}')
        np.savez_compressed(f'{CA}/ifg/{f}/{p}.tmp.npz',unw=u.astype('f4'),cc=c); os.replace(f'{CA}/ifg/{f}/{p}.tmp.npz',f'{CA}/ifg/{f}/{p}.npz'); n[0]+=1
    except Exception as e: n[1]+=1; print('FAIL',f,p,str(e)[:120],flush=True)
    if (n[0]+n[1])%100==0: print(n,round(time.time()-t0),flush=True)
with ThreadPoolExecutor(6) as ex: list(ex.map(job,jobs))
print('done',n,round(time.time()-t0))
