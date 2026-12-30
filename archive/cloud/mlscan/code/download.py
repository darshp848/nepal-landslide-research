"""Range-read the LiCSAR windows listed in regions.json. Polite: 6 parallel, retries, resumable."""
import os,sys,re,json,time,random,datetime as dt,numpy as np,requests,rasterio
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_CHUNK_SIZE='131072',GDAL_CACHEMAX='256')
B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/'; S=requests.Session()
D=lambda s:dt.datetime.strptime(s,'%Y%m%d')
def get(u):
    for i in range(5):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==200: return r
            if r.status_code in(403,404): return None
        except Exception: pass
        time.sleep(2**i+random.random())
def pick(f,a,b,n1=110,n2=60):
    r=get(f'{B}{int(f[:3])}/{f}/interferograms/'); P=sorted(set(re.findall(r'href="(\d{8}_\d{8})/?"',r.text)))
    P=[p for p in P if a<=p[:8] and p[9:]<=b]; d={p:(D(p[9:])-D(p[:8])).days for p in P}
    s=[p for p in P if d[p]<=24]; l=[p for p in P if 24<d[p]<=96]
    th=lambda L,n:[L[i] for i in np.unique(np.linspace(0,len(L)-1,min(n,len(L))).round().astype(int))] if L else []
    return th(s,n1)+th(l,n2)
def links(f,p):
    r=get(f'{B}{int(f[:3])}/{f}/interferograms/{p}')
    if r is None: return {}
    u=re.findall(r"href=['\"]([^'\"]*\.tif)['\"]",r.text); o={}
    for x in u:
        x=x.replace('data.ceda','dap.ceda')
        if not x.startswith('http'): x=f'{B}{int(f[:3])}/{f}/interferograms/{p}/'+x
        o[re.search(r'\.(geo\..*)\.tif$',x).group(1)]=x
    return o
def win(u,bb):
    for i in range(4):
        try:
            with rasterio.open('/vsicurl/'+u) as d:
                w=from_bounds(*bb,d.transform).round_offsets().round_lengths(); return d.read(1,window=w,boundless=True,fill_value=0)[:400,:400]
        except Exception as e:
            if '404' in str(e) or '403' in str(e): return None
            time.sleep(2**i+random.random())
def region(name,cfg,out):
    f=cfg['frame']; x,y=cfg['c']; bb=(x-.2,y-.2,x+.2,y+.2); os.makedirs(f'{out}/{name}',exist_ok=True); g=f'{out}/{name}/geo.npz'
    if not os.path.exists(g):
        G={}
        for k in 'ENU': G[k]=win(f'{B}{int(f[:3])}/{f}/metadata/{f}.geo.{k}.tif',bb)
        G['h']=win(f'{B}{int(f[:3])}/{f}/metadata/{f}.geo.hgt.tif',bb)
        np.savez(g,bb=bb,**G)
    P=pick(f,*cfg['period']); 
    def one(p):
        fn=f'{out}/{name}/{p}.npz'
        if os.path.exists(fn): return 1
        L=links(f,p); w=L.get('geo.diff_unfiltered_pha')
        if not w or 'geo.cc' not in L: return 0
        a=[win(w,bb),win(L['geo.cc'],bb),win(L['geo.unw'],bb) if 'geo.unw' in L else None]
        if a[0] is None or a[1] is None or a[0].shape!=(400,400): return 0
        u=a[2] if a[2] is not None else np.zeros((400,400)); np.savez_compressed(fn,w=np.where(a[0]==0,0,np.nan_to_num(np.round(a[0]*9000))).astype('i2'),c=a[1].astype('u1'),u=np.nan_to_num(u).astype('f2')); return 1
    t=time.time()
    with ThreadPoolExecutor(6) as ex: r=list(ex.map(one,P))
    print(name,f,'wanted',len(P),'got',sum(r),round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    R=json.load(open(sys.argv[1])); out=sys.argv[2]
    for n in (sys.argv[3].split(',') if len(sys.argv)>3 else R): region(n,R[n],out)
