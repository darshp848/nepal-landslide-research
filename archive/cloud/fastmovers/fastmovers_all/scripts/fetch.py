
"""Fetch windows of LiCSAR unfiltered phase, coherence and unwrapped phase, plus geometry, DEM and land cover."""
import os,re,json,time,sys,datetime as dt,numpy as np,requests
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='3',GDAL_HTTP_TIMEOUT='90',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CACHEMAX='256')
PAR=3  # polite: 403s appeared from the archive at 6 parallel readers
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject,Resampling
from concurrent.futures import ThreadPoolExecutor
C='./work/work/cache'; B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'
CEDA='https://dap.ceda.ac.uk/neodc/comet/data/licsar_products'
D=lambda e: dt.datetime.strptime(e,'%Y%m%d'); S=requests.Session()
def rd(url,box):
    with rasterio.open('/vsicurl/'+url) as ds:
        w=from_bounds(*box,ds.transform).round_offsets().round_lengths()
        return ds.read(1,window=w,boundless=True,fill_value=0 if ds.dtypes[0]=='uint8' else np.nan),ds.window_transform(w)
def sel(f,T,maxdt,days):
    ps=json.load(open(f'{C}/pairs_{f}.json')); return [p for p in ps if p[9:]<=T and (D(T)-D(p[:8])).days<=days and (D(p[9:])-D(p[:8])).days<=maxdt]
def box(la,lo,km): dy=km/111.; dx=km/(111.*np.cos(np.radians(la))); return (lo-dx,la-dy,lo+dx,la+dy)
def one(a):
    name,f,p,bx=a; out=f'{C}/win/{name}_{f}/{p}.npz'
    if os.path.exists(out): return 0
    err=''
    for k in range(4):
        try:
            h=S.get(f'{B}/{int(f[:3])}/{f}/interferograms/{p}',timeout=60).text      # small index file: gives the true address of each product
            u={g:(re.findall(r"href='([^']*"+re.escape(p)+r"\.geo\."+g+r"\.tif)'",h) or [''])[0].replace('data.ceda.ac.uk','dap.ceda.ac.uk') for g in ('cc','diff_unfiltered_pha','diff_pha','unw')}
            ph_=u['diff_unfiltered_pha'] or u['diff_pha']; flt=not u['diff_unfiltered_pha']
            if not (u['cc'] and ph_ and u['unw']): err='missing product'; break
            cc,tr=rd(u['cc'],bx); ph,_=rd(ph_,bx); un,_=rd(u['unw'],bx)
            np.savez(out+'.tmp.npz',flt=flt,cc=cc.astype('u1'),ph=np.round(np.nan_to_num(ph)*10000).astype('i2'),un=np.where(np.isfinite(un)&(un!=0),np.clip(np.round(np.nan_to_num(un)*300),-32000,32000),-32768).astype('i2'),tr=np.array(tr)[:6]); os.rename(out+'.tmp.npz',out); return 1
        except Exception as e: err=str(e)[:120]; time.sleep(4*2**k)
    open(f'{C}/fail.log','a').write(f'{name} {f} {p} {err}\n'); return -1
def geom(name,f,la,lo,km):
    out=f'{C}/win/{name}_{f}/geom.npz'
    if os.path.exists(out): return
    bx=box(la,lo,km); m=f'{B}/{int(f[:3])}/{f}/metadata/{f}.geo.'; m2=f'{B}.public/{int(f[:3])}/{f}/metadata/{f}.geo.'
    g={}
    for k in ['E','N','U','hgt']:
        try: g[k],tr=rd(m+k+'.tif',bx)
        except Exception: g[k],tr=rd(m2+k+'.tif',bx)
    H,W=g['U'].shape; pr=dict(dst_transform=tr,dst_crs='EPSG:4326')
    # Copernicus DEM on the same grid at 1/4 pixel for slope/aspect
    from affine import Affine
    t4=tr*Affine.scale(.25); dem=np.full((H*4,W*4),np.nan,'f4'); wc=np.zeros((H,W,4),'f4')
    for y in range(int(np.floor(bx[1])),int(np.floor(bx[3]))+1):
        for x in range(int(np.floor(bx[0])),int(np.floor(bx[2]))+1):
            n=f"Copernicus_DSM_COG_10_{'N' if y>=0 else 'S'}{abs(y):02d}_00_{'E' if x>=0 else 'W'}{abs(x):03d}_00_DEM"
            try:
                with rasterio.open(f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif') as ds:
                    t=np.full_like(dem,np.nan); reproject(rasterio.band(ds,1),t,dst_transform=t4,dst_crs='EPSG:4326',resampling=Resampling.bilinear,dst_nodata=np.nan); dem=np.where(np.isfinite(t),t,dem)
            except Exception as e: print('dem',n,str(e)[:80])
    for y in range(int(np.floor(bx[1]/3))*3,int(np.floor(bx[3]/3))*3+1,3):
        for x in range(int(np.floor(bx[0]/3))*3,int(np.floor(bx[2]/3))*3+1,3):
            n=f"{'N' if y>=0 else 'S'}{abs(y):02d}{'E' if x>=0 else 'W'}{abs(x):03d}"
            try:
                with rasterio.open(f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{n}_Map.tif') as ds:
                    t2=tr*Affine.scale(.2); a=np.zeros((H*5,W*5),'u1'); reproject(rasterio.band(ds,1),a,dst_transform=t2,dst_crs='EPSG:4326',resampling=Resampling.nearest)
                    for i,cl in enumerate(([10,20,95],[70],[80],[40,50])): wc[...,i]+=np.isin(a,cl).reshape(H,5,W,5).mean((1,3))
            except Exception as e: print('wc',n,str(e)[:80])
    np.savez(out,**g,dem=dem,wc=wc,tr=np.array(tr)[:6])
def fetch(name,f,la,lo,T,km=20,maxdt=60,days=120,prev=True,extra=()):
    os.makedirs(f'{C}/win/{name}_{f}',exist_ok=True); geom(name,f,la,lo,km); bx=box(la,lo,km)
    P=sel(f,T,maxdt,days); T0=str(int(T[:4])-1)+T[4:].replace('0229','0228')
    Q=sel(f,T0,maxdt,days) if prev else []
    t=time.time()
    with ThreadPoolExecutor(PAR) as ex: r=list(ex.map(one,[(name,f,p,bx) for p in P+Q]))
    json.dump(dict(T=T,cur=P,prev=Q,la=la,lo=lo),open(f'{C}/win/{name}_{f}/sel_{T}.json','w'))
    print(name,f,T,len(P),len(Q),'new',r.count(1),'fail',r.count(-1),round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    for a in json.load(open(sys.argv[1])): 
        try: fetch(**a)
        except Exception as e: print('ERR',a,repr(e)[:200],flush=True)
