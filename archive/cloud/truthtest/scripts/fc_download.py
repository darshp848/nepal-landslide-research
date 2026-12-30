"""fillcat download: whole-window reads of LiCSAR unfiltered phase + coherence. Three readers at most.
Any 403/429 from the archive stops EVERYTHING (task rule: stop where a site refuses or limits you). 404 = product missing, skipped.
Reads by ARRAY INDEX taken from the frame's own geometry file, not by coordinate label (the archive labels one grid in two ways)."""
import os,sys,json,time,threading,datetime as dt,numpy as np,requests
CA='/root/.ccr/ca-bundle.crt'
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='2',GDAL_HTTP_RETRY_DELAY='5',GDAL_HTTP_TIMEOUT='90',GDAL_CURL_CA_BUNDLE=CA,CURL_CA_BUNDLE=CA,GDAL_CACHEMAX='64',CPL_VSIL_CURL_CHUNK_SIZE='1048576')
import rasterio
from concurrent.futures import ThreadPoolExecutor
P='./work/fc/'; HH,WW=906,2053; W0,N0,ST=84.491,28.747,.001
D=lambda s:dt.datetime.strptime(s,'%Y%m%d'); days=lambda p:(D(p[9:])-D(p[:8])).days
STOP=threading.Event(); LOG=open(P+'download_log.csv','a'); L=threading.Lock()
FAST={1:['20181115','20191115'],2:['20221115','20231115']}            # end dates of the fast detector's 120-day windows
def in_fast(p,T): return p[9:]<=T and (D(T)-D(p[:8])).days<=120 and days(p)<=60
def select(pairs,period):
    """period 1: pairs that begin and end by 2019-12-31; period 2: begin on or after 2020-01-01. Fast windows first, then evenly thinned."""
    A=[p for p in pairs if days(p)<=96 and (p[9:]<='20191231' and p[:8]>='20150101' if period==1 else p[:8]>='20200101')]
    keep=set()
    for T in FAST[period]:
        T0=str(int(T[:4])-1)+T[4:]
        keep|={p for p in A if in_fast(p,T)}|{p for p in A if in_fast(p,T0) and days(p)<=24}
    th=lambda Z,n:[Z[i] for i in np.unique(np.linspace(0,len(Z)-1,min(max(n,0),len(Z))).round().astype(int))] if Z and n>0 else []
    s=[p for p in A if days(p)<=24]; l=[p for p in A if days(p)>24]
    keep|=set(th([p for p in s if p not in keep],110-sum(days(p)<=24 for p in keep)))
    keep|=set(th([p for p in l if p not in keep],70-sum(days(p)>24 for p in keep)))
    return sorted(keep)
SS=requests.Session()
def listed(f,p,k):
    """The archive's own index page of a pair gives the true address of each product (some sit on the gws server, not at CEDA)."""
    import re
    r=SS.get(f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/{int(f[:3])}/{f}/interferograms/{p}',timeout=60,verify=CA)
    if r.status_code in(403,429): raise RuntimeError('403 index')
    x=[u for u in re.findall(r"href=['\"]([^'\"]*\.geo\."+k+r"\.tif)['\"]",r.text)]; return x[0].replace('data.ceda.ac.uk','dap.ceda.ac.uk') if x else None
def one(a):
    f,p,ref=a; o=f'{P}ifg/{f}/{p}.npz'
    if os.path.exists(o): return 1
    if STOP.is_set(): return -9
    Z=f'https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/{int(f[:3])}/{f}/{p}/{p}.geo.'; r={}; lab={}; t=time.time()
    for k in ('cc','diff_unfiltered_pha'):
        url=Z+k+'.tif'
        for n in range(4):
            if STOP.is_set(): return -9
            try:
                with rasterio.open('/vsicurl/'+url) as d:
                    x0,y0=d.transform[2],d.transform[5]; sh=d.shape; tag=d.tags().get('AREA_OR_POINT')
                    rr,cc=(ref[0],ref[1]) if sh==(ref[2],ref[3]) else (int(round((y0-N0)/ST)),int(round((x0*-1+W0)/ST)))
                    r[k]=d.read(1,window=rasterio.windows.Window(cc,rr,WW,HH),boundless=True,fill_value=0); lab[k]=(x0,y0,tag,sh==(ref[2],ref[3])); break
            except Exception as e:
                s=str(e)
                if '403' in s or '429' in s:
                    STOP.set(); open(P+'REFUSED.txt','a').write(f'{time.ctime()} {f} {p} {k} {s[:300]}\n'); return -9
                if '404' in s or 'does not exist' in s:
                    u=listed(f,p,k) if url==Z+k+'.tif' else None
                    if u is None or u==url: break
                    url=u; continue
                time.sleep(4*2**n)
        if k not in r:
            with L: LOG.write(f'{f},{p},missing_{k},,,,\n'); LOG.flush()
            return 0
    ph=np.nan_to_num(r['diff_unfiltered_pha']); cc=r['cc'].astype('u1')
    np.savez(o+'.tmp.npz',w=np.round(ph*9000).astype('i2'),c=cc); os.rename(o+'.tmp.npz',o)
    with L: LOG.write(f"{f},{p},ok,{time.time()-t:.1f},{lab['cc'][0]:.5f}|{lab['cc'][2]}|{lab['cc'][3]},{lab['diff_unfiltered_pha'][0]:.5f}|{lab['diff_unfiltered_pha'][2]}|{lab['diff_unfiltered_pha'][3]},{int((cc>0).sum())}\n"); LOG.flush()
    return 1
if __name__=='__main__':
    PL=json.load(open(P+'pairs.json')); frames=sys.argv[1].split(','); SEL={}
    for f in frames:
        ref=np.load(P+f'geom/{f}.npz')['ref'].tolist(); os.makedirs(P+'ifg/'+f,exist_ok=True)
        for q in (1,2): SEL[q]=select(PL[f],q)
        json.dump(SEL,open(P+f'ifg/{f}/sel.json','w'))
        t=time.time(); J=[(f,p,ref) for q in (1,2) for p in SEL[q]]
        with ThreadPoolExecutor(3) as ex: r=list(ex.map(one,J))
        print(f,'wanted',len(SEL[1]),len(SEL[2]),'got',r.count(1),'missing',r.count(0),'not tried',r.count(-9),round(time.time()-t),'s',flush=True)
        if STOP.is_set(): print('ARCHIVE REFUSED: stopped, see REFUSED.txt',flush=True); break
    print('END',flush=True)
