"""Shared grid, height, ice and terrain functions. 90 m equal-area cells."""
import numpy as np, zipfile, glob, pathlib, math, io, warnings
import rasterio, geopandas as gpd
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from pyproj import Transformer
from numba import njit, prange
from scipy import ndimage as ndi
D=pathlib.Path('./work/data'); RES=90.0

class Grid:
    def __init__(s,lat0,lon0,x0,y0,nx,ny):   # x0,y0 = upper-left corner
        s.crs=f'+proj=laea +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m +no_defs'
        s.x0,s.y0,s.nx,s.ny=x0,y0,nx,ny; s.T=from_origin(x0,y0,RES,RES); s.shape=(ny,nx)
        s.fw=Transformer.from_crs(4326,s.crs,always_xy=True); s.bw=Transformer.from_crs(s.crs,4326,always_xy=True)
    def rc(s,lon,lat):
        x,y=s.fw.transform(np.asarray(lon,float),np.asarray(lat,float))
        return np.floor((s.y0-y)/RES).astype(int),np.floor((x-s.x0)/RES).astype(int)
    def lonlat(s,r,c): return s.bw.transform(s.x0+(np.asarray(c)+.5)*RES,s.y0-(np.asarray(r)+.5)*RES)
    def bounds_ll(s,pad=.05):
        c=np.linspace(0,s.nx,20); r=np.linspace(0,s.ny,20); C,Rr=np.meshgrid(c,r)
        lo,la=s.bw.transform(s.x0+C*RES,s.y0-Rr*RES); return la.min()-pad,la.max()+pad,lo.min()-pad,lo.max()+pad

def nm(la,lo): return ('N%02d'%la)+('E%03d'%lo if lo>=0 else 'W%03d'%-lo)
def tl(g):
    a0,a1,o0,o1=g.bounds_ll(0); return [(a,o) for a in range(math.floor(a0),math.floor(a1)+1) for o in range(math.floor(o0),math.floor(o1)+1)]

def _mosaic(g,items):
    """items: (value array, ok mask, transform). Returns weighted mean of ok heights and the share of ok weight per 90 m cell."""
    num=np.zeros(g.shape,'f8'); den=np.zeros(g.shape,'f8'); tot=np.zeros(g.shape,'f8')
    for a,ok,t in items:
        rs=Resampling.average if abs(t.e)*111000<60 else Resampling.bilinear
        def rp(z,nod=-9999.):
            o=np.full(g.shape,-9999.,'f4'); reproject(z.astype('f4'),o,src_transform=t,src_crs='EPSG:4326',dst_transform=g.T,dst_crs=g.crs,src_nodata=nod,dst_nodata=-9999.,resampling=rs); return o
        w=rp(ok.astype('f4')); h=rp(np.where(ok,a,-9999.)); inn=w>-9000; good=inn&(h>-9000)&(w>0)
        num[good]+=(h*w)[good]; den[good]+=w[good]; tot[inn]+=1
    with np.errstate(all='ignore'): return num/den, den/np.maximum(tot,1)

def srtm(g,res=1):
    """SRTM v2.1 with its own voids left as voids. 1 arc-second where released (Alaska), else 3 arc-second."""
    it=[]
    for a,o in tl(g):
        f=D/('srtm' if res==1 else 'srtm3')/(nm(a,o)+'.hgt.zip')
        if not f.exists() or a>=60: continue
        z=zipfile.ZipFile(f); b=z.read(z.namelist()[0]); n=int((len(b)//2)**.5); A=np.frombuffer(b,'>i2').reshape(n,n).astype('f4'); d=1/(n-1)
        it.append((A,A>-1000,from_origin(o-d/2,a+1+d/2,d,d)))
    H,s=_mosaic(g,it); H[s<.5]=np.nan; return H.astype('f4')

def cop(g,codes):
    it=[]
    for a,o in tl(g):
        f=D/'cop'/(nm(a,o)+'_DEM.tif')
        if not f.exists(): continue
        with rasterio.open(f) as s: A=s.read(1); t=s.transform
        F=rasterio.open(D/'cop'/(nm(a,o)+'_FLM.tif')).read(1); it.append((A,np.isin(F,codes),t))
    H,s=_mosaic(g,it); H[s<.5]=np.nan; return H.astype('f4')

RGIF={'01':'01_rgi62_Alaska','13':'13_rgi62_CentralAsia','14':'14_rgi62_SouthAsiaWest','15':'15_rgi62_SouthAsiaEast'}
_rgi={}
def rgi(reg):
    if reg not in _rgi:
        if not (D/'rgi'/reg).exists():
            z=zipfile.ZipFile(D/'rgi/rgi62.zip'); k=[n for n in z.namelist() if RGIF[reg] in n][0]
            zipfile.ZipFile(io.BytesIO(z.read(k))).extractall(D/'rgi'/reg)
        _rgi[reg]=gpd.read_file(glob.glob(str(D/'rgi'/reg/'**/*.shp'),recursive=True)[0])[['RGIId','geometry']]
    return _rgi[reg]

def ice(g,regs):
    """glacier number per cell (index into list, -1 none) and published ice thickness (Farinotti 2019)."""
    a0,a1,o0,o1=g.bounds_ll(); ids=[]; shp=[]; th=np.zeros(g.shape,'f4')
    for reg in regs:
        q=rgi(reg).cx[o0:o1,a0:a1]; z=zipfile.ZipFile(D/'ice'/f'thick_{reg}.zip'); names={n.split('/')[-1]:n for n in z.namelist()}
        for i,geo in zip(q.RGIId,q.to_crs(g.crs).geometry):
            ids.append(i); shp.append((geo,len(ids)-1))
            f=names.get(f'{i}_thickness.tif')
            if f is None: continue
            with MemoryFile(z.read(f)) as m, m.open() as s:
                A=s.read(1).astype('f4'); A=np.where(np.isfinite(A)&(A>0),A,0)
                b=rasterio.warp.transform_bounds(s.crs,g.crs,*s.bounds); c0=max(0,int((b[0]-g.x0)//RES)-1); c1=min(g.nx,int((b[2]-g.x0)//RES)+2); r0=max(0,int((g.y0-b[3])//RES)-1); r1=min(g.ny,int((g.y0-b[1])//RES)+2)
                if c1<=c0 or r1<=r0: continue
                o=np.zeros((r1-r0,c1-c0),'f4'); reproject(A,o,src_transform=s.transform,src_crs=s.crs,dst_transform=from_origin(g.x0+c0*RES,g.y0-r0*RES,RES,RES),dst_crs=g.crs,resampling=Resampling.average if abs(s.transform.a)<90 else Resampling.bilinear)
                th[r0:r1,c0:c1]=np.maximum(th[r0:r1,c0:c1],o)
    gid=rasterize(shp,g.shape,fill=-1,transform=g.T,dtype='int32') if shp else np.full(g.shape,-1,'int32')
    return gid,ids,th

def slope_aspect(Z):
    p=np.pad(Z.astype('f8'),1,constant_values=np.nan)
    a,b,c,d,f,gg,h,i=p[:-2,:-2],p[:-2,1:-1],p[:-2,2:],p[1:-1,:-2],p[1:-1,2:],p[2:,:-2],p[2:,1:-1],p[2:,2:]
    dx=((c+2*f+i)-(a+2*d+gg))/(8*RES); dy=((a+2*b+c)-(gg+2*h+i))/(8*RES)   # east, north rise
    s=np.degrees(np.arctan(np.hypot(dx,dy))); m=np.hypot(dx,dy)+1e-9
    return np.where(np.isfinite(Z),s,np.nan).astype('f4'),(-dy/m).astype('f4'),(-dx/m).astype('f4')   # slope, facing north, facing east

def disk(r):
    k=int(r//RES)+1; y,x=np.mgrid[-k:k+1,-k:k+1]; m=np.hypot(x,y)*RES<=r+1e-6; return y[m],x[m]

@njit(parallel=True)
def snap(S,dy,dx):
    """for each cell the steepest cell within 500 m; ties: first in scan order"""
    ny,nx=S.shape; out=np.full((ny,nx),-1,np.int64)
    for i in prange(ny):
        for j in range(nx):
            b=-1.; w=-1
            for k in range(len(dy)):
                r=i+dy[k]; c=j+dx[k]
                if r<0 or c<0 or r>=ny or c>=nx: continue
                v=S[r,c]
                if v>b: b=v; w=r*nx+c
            out[i,j]=w
    return out

@njit(parallel=True)
def cone(Z,tanphi,dy,dx,dist):
    """Stable surface: the highest surface nowhere steeper than phi that lies on or under the terrain. Missing cells set no limit."""
    ny,nx=Z.shape; out=np.full((ny,nx),np.nan,np.float32); zmin=np.inf
    for i in range(ny):
        for j in range(nx):
            if Z[i,j]<zmin: zmin=Z[i,j]
    for i in prange(ny):
        for j in range(nx):
            z=Z[i,j]
            if not (z==z): continue
            b=z
            for k in range(len(dy)):
                q=tanphi*dist[k]
                if q+zmin>=b: break
                r=i+dy[k]; c=j+dx[k]
                if r<0 or c<0 or r>=ny or c>=nx: continue
                v=Z[r,c]+q
                if v<b: b=v
            out[i,j]=b
    return out
def excess(Z,phi):
    t=math.tan(math.radians(phi)); k=int((np.nanmax(Z)-np.nanmin(Z))/t/RES)+1
    y,x=np.mgrid[-k:k+1,-k:k+1]; d=np.hypot(x,y)*RES; m=(d>0)&(d<=k*RES); o=np.argsort(d[m],kind='stable')
    S=cone(Z.astype('f4'),t,y[m][o].astype('i4'),x[m][o].astype('i4'),d[m][o].astype('f4')); return Z-S

def patch_cells(rc,area_km2,shape):
    dy,dx=disk(math.sqrt(area_km2*1e6/math.pi)); r=rc[0]+dy; c=rc[1]+dx; k=(r>=0)&(c>=0)&(r<shape[0])&(c<shape[1]); return r[k],c[k],dy[k],dx[k]
def primary(E,rc,area_km2):
    """volume of the largest connected body of rock above the surface inside the patch / patch area = metres"""
    r,c,dy,dx=patch_cells(rc,area_km2,E.shape); k=max(abs(dy).max(),abs(dx).max()); W=np.full((2*k+1,2*k+1),np.nan); W[dy+k,dx+k]=E[r,c]
    ok=np.isfinite(W); n=ok.sum()
    if n==0: return np.nan
    L,m=ndi.label(ok&(np.nan_to_num(W)>0),np.ones((3,3)))
    if m==0: return 0.
    return float(ndi.sum(np.nan_to_num(W),L,range(1,m+1)).max()/n)
