"""Read the case window of unw + cc for every pair of the S5 frames (<=96 d, or 300-430 d for loop checks) up to the cut-off. <=6 parallel per host. argv: ids. Restartable."""
import sys,os,json,time,threading; os.environ.setdefault('GDAL_CURL_CA_BUNDLE','/root/.ccr/ca-bundle.crt')
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_CONNECTTIMEOUT='20',GDAL_HTTP_MAX_RETRY='3',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',CPL_VSIL_CURL_CACHE_SIZE='64000000')
sys.path.insert(0,'./work/fvc/code'); from fv_lib import *; import rasterio; from rasterio.windows import Window; from concurrent.futures import ThreadPoolExecutor
PR=json.load(open(F+'work/pairs.json')); TAG={}; SEM={'g':threading.Semaphore(6),'c':threading.Semaphore(6)}
def url(h,f,p,k): t=int(f[:3]); return (f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/{t}/{f}/interferograms/{p}/{p}.geo.{k}.tif' if h=='g' else f'https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/{t:02d}/{f}/{p}/{p}.geo.{k}.tif')
def rd(h,f,p,k,win,shape):
    with SEM[h]:
        with rasterio.open('/vsicurl/'+url(h,f,p,k)) as d:
            if max(abs(d.shape[0]-shape[0]),abs(d.shape[1]-shape[1]))>3: raise ValueError(f'shape {d.shape}')
            t=d.transform; TAG[(f,p,k)]=[round(t.c,7),round(t.f,7),t.a,d.tags().get('AREA_OR_POINT'),d.shape[0],d.shape[1]]   # corner as GDAL reads it
            return d.read(1,window=Window(*win),boundless=True,fill_value=0)
FULL=json.load(open(F+'work/full_history_ids.json'))   # failed S6 with a 4-year frame: read again in full (freeze_log note b)
def pick(f,cut,J):
    P=[p for p in PR[f] if D(p[9:])<=cut and (days(p)<=96 or 300<=days(p)<=430)]
    if J['frames'][f]['pairs'][0]>600 and J['id'] not in FULL: P=[p for p in P if D(p[:8])>=cut-dt.timedelta(365.25*4)]   # frames with > 600 pairs: last 4 years only
    return P
def main(id):
    J=json.load(open(f'{F}geom/{id}.json')); cut=dt.datetime.strptime(J['cut'],'%Y-%m-%d')
    for f in J.get('use',[]):
        dd=f'{F}raw/{id}/{f}'; 
        if os.path.exists(dd+'/DONE') : continue
        os.makedirs(dd,exist_ok=True); P=pick(f,cut,J); json.dump(P,open(dd+'/pairs.json','w')); m=J['frames'][f]; H,W=np.load(f'{F}geom/{id}.npz')['dem'].shape; win=(*m['win'],W,H); n=len(P); t0=time.time()
        new=not os.path.exists(dd+'/st.npy'); U=np.lib.format.open_memmap(dd+'/u.npy','w+' if new else 'r+',*(('f4',(n,H,W)) if new else ())); Cc=np.lib.format.open_memmap(dd+'/c.npy','w+' if new else 'r+',*(('u1',(n,H,W)) if new else ())); st=np.zeros(n,'u1') if new else np.load(dd+'/st.npy'); pref=['g']; err=[]
        def job(i):
            if st[i]: return
            e=None
            for a in range(3):
                for h in ([pref[0]]+[x for x in 'gc' if x!=pref[0]]):
                    try: u=rd(h,f,P[i],'unw',win,m['shape']); c=rd(h,f,P[i],'cc',win,m['shape']); U[i]=u; Cc[i]=c; st[i]=1; pref[0]=h; i%40==0 and np.save(dd+'/st.npy',st); return
                    except Exception as x: e=str(x)[:90]
                time.sleep(2*(a+1))
                if '404' in e or '403' in e: 
                    if a>=1: break
            st[i]=2; err.append(P[i]+' '+e)
        try:
            with ThreadPoolExecutor(8) as ex: list(ex.map(job,range(n)))
        finally: U.flush();Cc.flush();np.save(dd+'/st.npy',st)
        json.dump({f'{p}|{k}':v for (g_,p,k),v in list(TAG.items()) if g_==f},open(dd+'/tags.json','w')); json.dump(err,open(dd+'/err.json','w')); open(dd+'/DONE','w').write(''); print(id,f,n,'ok',int((st==1).sum()),'missing',int((st==2).sum()),round(time.time()-t0),'s',err[:1],flush=True)
    open(f'{F}raw/{id}.ready','w').write('')
def run(i):
    if os.path.exists(f'{F}maps/{i}.npz') or os.path.exists(f'{F}raw/{i}.ready'): return
    while sum(f.endswith('.ready') for f in os.listdir(F+'raw'))>=5: time.sleep(10)   # disk: at most 6 cases waiting
    try: main(i)
    except Exception as e: print(i,'DOWNLOAD ERR',repr(e)[:200],flush=True)
CEDA='chamoli_2021 brienz_2023 blatten_birch_2025 fluchthorn_2023 gl_bukadaban2022 hma6 usgs326 elliot_creek_2020 alausi_2023 piz_cengalo_2017 joffre_peak_2019 usgs215 usgs284 sedongpu_2018 achoma_2020'.split()   # mostly on the second server
if __name__=='__main__':   # two lanes, one per server, two cases each; they share the limit of 6 requests per host
    L=[[i for i in sys.argv[1:] if (i in CEDA)==k] for k in (True,False)]; ex=[ThreadPoolExecutor(2),ThreadPoolExecutor(2)]
    [e.map(run,l) for e,l in zip(ex,L)]; [e.shutdown(wait=True) for e in ex]
