"""Shared pieces for icefoot. 30 m grid of the outlines (EPSG:3338). Nothing here looks at an outcome."""
import numpy as np, pandas as pd, pathlib, math, json, warnings, datetime as dt
import rasterio, pyogrio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from pyproj import Transformer
from numba import njit, prange
from scipy import ndimage as ndi
D=pathlib.Path('./work/data'); PK=pathlib.Path('./work/pkt'); O=pathlib.Path('./work/icefoot'); FZ=O/'frozen'; TB=O/'tables'; W=D/'work'; W.mkdir(exist_ok=True)
REG=['STE','GLBA','CHU']; SEED=20261224; R=30.0; YEARS=list(range(1986,2021,2))
TO=Transformer.from_crs(4326,3338,always_xy=True); BK=Transformer.from_crs(3338,4326,always_xy=True)
# ---- grid: edges sit on the outlines' own pixel edges (x = 25 mod 30, y = 15 mod 30)
def grid(reg,G=None):
    f=W/f'grid_{reg}.json'
    if f.exists(): return json.load(open(f))
    k=G[G.region==reg]; x,y=TO.transform(k.lon.values,k.lat.values); m=7000
    x0=math.floor((x.min()-m-25)/30)*30+25; y1=math.ceil((y.max()+m-15)/30)*30+15; nx=int((x.max()+m-x0)//30)+1; ny=int((y1-(y.min()-m))//30)+1
    g=dict(x0=x0,y1=y1,nx=nx,ny=ny); json.dump(g,open(f,'w')); return g
def tf(g): return from_origin(g['x0'],g['y1'],R,R)
def rc(g,lon,lat):
    x,y=TO.transform(np.asarray(lon,float),np.asarray(lat,float)); return np.floor((g['y1']-y)/R).astype(np.int64),np.floor((x-g['x0'])/R).astype(np.int64)
def outline(reg,g,y,kind='overall'):
    """glacier size (km2) per 30 m cell, 0 = no ice. 'overall' holds clean ice AND ice under rubble."""
    f=W/f'{kind}_{reg}_{y}.npy'
    if f.exists(): return np.load(f)
    n={'overall':f'AK_{y}_overall_glacier_covered_area.shp','debris':f'AK_{y}_supraglacial_debris_area.shp'}[kind]
    b=(g['x0'],g['y1']-g['ny']*R,g['x0']+g['nx']*R,g['y1']); q=pyogrio.read_dataframe(D/'g10040'/n,bbox=b,columns=['GN_area','GN_comp_ye'])
    assert set(q.GN_comp_ye.astype(int))=={y},(y,set(q.GN_comp_ye))
    a=rasterize(((s,float(max(v,.001))) for s,v in zip(q.geometry,q.GN_area.astype(float))),(g['ny'],g['nx']),fill=0,transform=tf(g),dtype='float32'); np.save(f,a); return a
def disk(r_m):
    k=int(r_m//R)+1; y,x=np.mgrid[-k:k+1,-k:k+1]; m=np.hypot(x,y)*R<=r_m+1e-6; return y[m].astype(np.int32),x[m].astype(np.int32)
def ordered(r_m):
    dy,dx=disk(r_m); d=np.hypot(dy,dx)*R; o=np.argsort(d,kind='stable'); return dy[o],dx[o],d[o]
DZ=disk(500.); D3=ordered(3000.); DS=ordered(1500.)
def smooth(Z,width=500.):
    """moving mean over a circle 500 m wide; gaps ignored, missing where under half is known"""
    dy,dx=disk(width/2); k=int(max(abs(dy).max(),1)); K=np.zeros((2*k+1,2*k+1)); K[dy+k,dx+k]=1; K/=K.sum()
    from scipy.signal import oaconvolve
    ok=np.isfinite(Z); n=oaconvolve(ok.astype('f8'),K,'same'); s=oaconvolve(np.where(ok,Z,0.).astype('f8'),K,'same')
    with np.errstate(all='ignore'): return np.where(n>=.5,s/n,np.nan).astype('f4')
@njit(parallel=True)
def find_feet(S,ice,cov,ri,ci,dy,dx,dd):
    """Foot = nearest ice cell, 100 m or more lower, within 45 degrees of straight down, within 3 km.
    returns foot row, col, distance, unit direction (row,col), code: 0 ok, 1 no ice in reach, 2 cannot be measured"""
    n=len(ri); fr=np.full(n,-1); fc=np.full(n,-1); fd=np.full(n,np.nan); ur=np.full(n,np.nan); uc=np.full(n,np.nan); code=np.full(n,2); ny,nx=S.shape; c45=math.sqrt(.5)
    for i in prange(n):
        r=ri[i]; c=ci[i]
        if r<2 or c<2 or r>=ny-2 or c>=nx-2: continue
        gr=(S[r+1,c]-S[r-1,c]); gc=(S[r,c+1]-S[r,c-1]); m=math.hypot(gr,gc)
        if not (m>0) or not (S[r,c]==S[r,c]): continue
        a=-gr/m; b=-gc/m; ur[i]=a; uc[i]=b; code[i]=1
        for k in range(len(dy)):
            if dd[k]==0: continue
            if (dy[k]*a+dx[k]*b)*30.0/dd[k]<c45: continue
            y=r+dy[k]; x=c+dx[k]
            if y<0 or x<0 or y>=ny or x>=nx or not cov[y,x] or not (S[y,x]==S[y,x]): code[i]=2; break
            if ice[y,x]>0 and S[r,c]-S[y,x]>=100.0:
                fr[i]=y; fc[i]=x; fd[i]=dd[k]; code[i]=0; break
    return fr,fc,fd,ur,uc,code
@njit(parallel=True)
def zone(a,b,cov,fr,fc,dy,dx):
    """shares of the 500 m circle: lost (ice in a, none in b), gained, ice in a, ice in b, covered by the data set, foot itself free in b"""
    n=len(fr); o=np.full((n,6),np.nan); ny,nx=a.shape
    for i in prange(n):
        if fr[i]<0: continue
        l=g=p=q=v=0
        for k in range(len(dy)):
            y=fr[i]+dy[k]; x=fc[i]+dx[k]
            if y<0 or x<0 or y>=ny or x>=nx or not cov[y,x]: continue
            v+=1; A=a[y,x]>0; B=b[y,x]>0; p+=A; q+=B; l+=(A and not B); g+=(B and not A)
        if v==0: continue
        o[i,0]=l/v; o[i,1]=g/v; o[i,2]=p/v; o[i,3]=q/v; o[i,4]=v/len(dy); o[i,5]=1.0 if b[fr[i],fc[i]]<=0 else 0.0
    return o
@njit(parallel=True)
def icebelow(S,b,cov,fr,fc,ur,uc,dy,dx):
    """share under ice of the ground within 1.5 km of the foot, on its downhill side and no higher than the foot"""
    n=len(fr); o=np.full(n,np.nan); ny,nx=S.shape
    for i in prange(n):
        if fr[i]<0: continue
        s0=S[fr[i],fc[i]]; t=h=u=0
        for k in range(len(dy)):
            if dy[k]*ur[i]+dx[k]*uc[i]<0: continue
            y=fr[i]+dy[k]; x=fc[i]+dx[k]
            if y<0 or x<0 or y>=ny or x>=nx: u+=1; continue
            if not (S[y,x]<=s0): continue
            if not cov[y,x]: u+=1; continue
            t+=1; h+=b[y,x]>0
        if t>=50 and u<=.2*(t+u): o[i]=h/t
    return o
# ---- which outline belongs to which date
def last_outline(first,back=0):
    """label year y uses pictures of 20 July - 20 September of y-1 and y; all must end before the first possible day"""
    y=[q for q in YEARS if dt.date(q,9,20)<pd.Timestamp(first).date()]; return y[-1]-back if y and y[-1]-back>=1986 else None
def start_outline(first,n=10,y0=None):
    t=pd.Timestamp(first); t=t.year+(t.dayofyear-1)/365.25-n; y=min(YEARS,key=lambda q:abs(q+.135-t)); return y
def near(x,y,ex,ey): return np.full(len(np.atleast_1d(x)),1e6) if len(ex)==0 else np.sqrt(((np.atleast_1d(x)[:,None]-ex)**2+(np.atleast_1d(y)[:,None]-ey)**2).min(1))
def rock(d): return (d.rk_meta+2*d.rk_plut+3*d.rk_volc).round().astype(int)
def load_tables():
    C=pd.read_csv(PK/'cases.csv',parse_dates=['first','last']); C=C[C.region!='HMA'].copy(); G=pd.read_parquet(PK/'ground.parquet'); RJ=json.load(open(PK/'regions.json'))
    for d in (C,G): d['z']=d.elev_z*d.region.map(lambda r:RJ[r]['elev_sd']).astype(float)+d.region.map(lambda r:RJ[r]['elev_mean']).astype(float); d['rk']=rock(d)
    return C.reset_index(drop=True),G.reset_index(drop=True)
