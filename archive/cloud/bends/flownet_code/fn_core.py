
"""Shared functions: DEM mosaics, flow routing, river nodes, flow model."""
import os, numpy as np, rasterio
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from numba import njit
from pyproj import Transformer
RES=30.0
def mosaic(D,tiles,bbox,epsg,res=RES,resampling=Resampling.bilinear):
    l,b,r,t=transform_bounds("EPSG:4326",f"EPSG:{epsg}",*bbox)
    l,t=np.floor(l/res)*res,np.ceil(t/res)*res; w,h=int((r-l)/res),int((t-b)/res); T=from_origin(l,t,res,res)
    out=np.full((h,w),np.nan,np.float32)
    for p in tiles:
        with rasterio.open(p) as s:
            a=np.full((h,w),np.nan,np.float32)
            reproject(rasterio.band(s,1),a,dst_transform=T,dst_crs=f"EPSG:{epsg}",resampling=resampling,dst_nodata=np.nan)
            m=np.isfinite(a)&~np.isfinite(out); out[m]=a[m]
    return out,T
DY=np.array([-1,-1,-1,0,0,1,1,1]); DX=np.array([-1,0,1,-1,1,-1,0,1])
@njit
def priority_flood(z):
    """Priority flood (Barnes et al. 2014). Returns the downstream cell of each cell (-1 at the edge) and the fill order."""
    h,w=z.shape; n=h*w; zf=z.ravel(); down=np.full(n,-1,np.int32); done=np.zeros(n,np.uint8); order=np.empty(n,np.int32)
    hk=np.empty(n,np.float32); hi=np.empty(n,np.int32); m=0; k=0
    dy=(-1,-1,-1,0,0,1,1,1); dx=(-1,0,1,-1,1,-1,0,1)
    def dummy(): return 0
    for y in range(h):
        for x in range(w):
            i=y*w+x
            if np.isnan(zf[i]): done[i]=2; continue
            edge=(y==0 or x==0 or y==h-1 or x==w-1)
            if not edge:
                for q in range(8):
                    if np.isnan(zf[(y+dy[q])*w+x+dx[q]]): edge=True; break
            if edge:
                done[i]=1; c=m; m+=1
                while c>0:
                    p=(c-1)//2
                    if hk[p]<=zf[i]: break
                    hk[c]=hk[p]; hi[c]=hi[p]; c=p
                hk[c]=zf[i]; hi[c]=i
    while m>0:
        lev=hk[0]; i=hi[0]; m-=1
        if m>0:
            kv=hk[m]; iv=hi[m]; c=0
            while True:
                a=2*c+1
                if a>=m: break
                if a+1<m and hk[a+1]<hk[a]: a+=1
                if hk[a]>=kv: break
                hk[c]=hk[a]; hi[c]=hi[a]; c=a
            hk[c]=kv; hi[c]=iv
        order[k]=i; k+=1; y=i//w; x=i%w
        # steepest neighbours are handled by pop order; flat and pit cells drain to the cell that reached them first
        for q in range(8):
            yy=y+dy[q]; xx=x+dx[q]
            if yy<0 or xx<0 or yy>=h or xx>=w: continue
            j=yy*w+xx
            if done[j]: continue
            done[j]=1; down[j]=i; v=zf[j] if zf[j]>lev else lev
            c=m; m+=1
            while c>0:
                p=(c-1)//2
                if hk[p]<=v: break
                hk[c]=hk[p]; hi[c]=hi[p]; c=p
            hk[c]=v; hi[c]=j
    return down,order[:k]
@njit
def steepest(z,down,order):
    """Replace the flood pointer by the steepest downhill neighbour where one exists that was popped earlier (no loops)."""
    h,w=z.shape; zf=z.ravel(); rank=np.empty(h*w,np.int32); rank[:]=2**31-1
    for k in range(order.size): rank[order[k]]=k
    out=down.copy(); dy=(-1,-1,-1,0,0,1,1,1); dx=(-1,0,1,-1,1,-1,0,1)
    for k in range(order.size):
        i=order[k]
        if down[i]<0: continue
        y=i//w; x=i%w; best=0.0; bj=-1
        for q in range(8):
            yy=y+dy[q]; xx=x+dx[q]
            if yy<0 or xx<0 or yy>=h or xx>=w: continue
            j=yy*w+xx
            if rank[j]>=rank[i]: continue
            s=(zf[i]-zf[j])/(1.41421356 if dy[q]*dx[q]!=0 else 1.0)
            if s>best: best=s; bj=j
        if bj>=0: out[i]=bj
    return out
@njit
def accumulate(down,order):
    acc=np.ones(down.size,np.float32)
    for k in range(order.size-1,-1,-1):
        i=order[k]; d=down[i]
        if d>=0: acc[d]+=acc[i]
    return acc
@njit
def dist_out(down,order,w,res):
    d=np.zeros(down.size,np.float32)
    for k in range(order.size):
        i=order[k]; j=down[i]
        if j>=0: d[i]=d[j]+(res if (abs(i-j)==1 or abs(i-j)==w) else res*1.41421356)
    return d
@njit
def path(down,i,stop=-1,nmax=60000):
    out=np.empty(nmax,np.int32); n=0
    while i>=0 and n<nmax:
        out[n]=i; n+=1
        if i==stop: break
        i=down[i]
    return out[:n]
@njit
def mono(z):
    """River bed profile that never rises downstream: running minimum."""
    o=z.copy()
    for k in range(1,o.size):
        if o[k]>o[k-1]: o[k]=o[k-1]
    return o
def smooth_slope(d,z,win):
    """Slope over a window of length win (m) centred on each point; d is distance from the start, rising."""
    a=np.interp(d-win/2,d,z); b=np.interp(d+win/2,d,z); la=np.clip(d-win/2,d[0],None); lb=np.clip(d+win/2,None,d[-1])
    return np.maximum((a-b)/np.maximum(lb-la,1.0),0.0)
def flow(d,z,V,c,X0,p,f=1.0,Q0=None,base=0.0,vmax=80.0,smin=0.001,acc_km2=None,x0=0.0):
    """Front speed, arrival time (s) and peak flow along a path. d (m), z (m) from the start; V in m3; f = event speed factor."""
    S=np.maximum(np.where(d<4000,smooth_slope(d,z,1000.0),smooth_slope(d,z,3000.0)),smin)
    q0=0.1*V**0.833 if Q0 is None else Q0
    X=X0*(V/27e6)**(1/3)
    Q=q0*(1+np.maximum(d-x0,0)/X)**(-p)
    Qt=Q+(base*acc_km2 if acc_km2 is not None else 0.0)
    v=np.clip(f*c*2.1*(Qt*S)**(1/3),0.5,vmax)
    t=np.concatenate([[0],np.cumsum(np.diff(d)/(0.5*(v[1:]+v[:-1])))])
    return v,t,Qt
def xy(epsg): return Transformer.from_crs("EPSG:4326",f"EPSG:{epsg}",always_xy=True)

def carve(z,T,epsg,water_parquet,river=100.0,stream=30.0):
    """Lower the DEM along mapped rivers, for routing only: slot gorges are narrower than a 30 m cell."""
    import pyarrow.parquet as pq, shapely
    from rasterio.features import rasterize
    t=pq.read_table(water_parquet,columns=["class","geometry"]).to_pandas(); tr=xy(epsg); out=z.copy()
    from scipy.ndimage import minimum_filter; zm=minimum_filter(np.where(np.isfinite(z),z,9e3),15)
    for cl,dep in (("stream",stream),("river",river)):
        g=shapely.from_wkb(t.geometry[t["class"]==cl].values); g=[x for x in g if x.geom_type in("LineString","MultiLineString")]
        g=[shapely.transform(x,lambda a:np.column_stack(tr.transform(a[:,0],a[:,1]))) for x in g]
        m=rasterize([(x,1) for x in g],out_shape=z.shape,transform=T,fill=0,all_touched=True,dtype="uint8")>0
        out=np.where(m&np.isfinite(z),zm-dep,out).astype(np.float32)
    return out
