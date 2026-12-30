"""Terrain, ice and outline helpers on a 10 m grid (EPSG:3413). Uses only Copernicus GLO-30, RGI 6.2 and ESA WorldCover: no dated strip heights."""
from common import *
import rasterio, cv2, pickle
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from rasterio.features import rasterize
from rasterio.windows import from_bounds
from shapely.strtree import STRtree
from scipy import ndimage as ndi
G=10.0; SRC_FRAC=0.35
_rgi=None
def rgi():
    global _rgi
    if _rgi is None:
        p=WORK+'rgi_north.pkl'
        if os.path.exists(p): _rgi=pickle.load(open(p,'rb'))
        else:
            gs=[]; Z=zipfile.ZipFile(WORK+'rgi62.zip')
            for n in ['01_rgi62_Alaska.zip','02_rgi62_WesternCanadaUS.zip','05_rgi62_GreenlandPeriphery.zip','06_rgi62_Iceland.zip']:
                r,c=shp(io.BytesIO(Z.read(n)),enc='latin1')
                for s in r.iterShapes():
                    if s.bbox[3]>54:
                        g=sg.shape(s.__geo_interface__); gs.append(g if g.is_valid else g.buffer(0))
            _rgi=gs; pickle.dump(gs,open(p,'wb'))
        _rgi=(_rgi,STRtree(_rgi))
    return _rgi
def tile_read(urls,tr,shape,resamp,nod,dtype='float32'):
    out=np.full(shape,nod,dtype)
    for u in urls:
        for k in range(4):
            try:
                with rasterio.open(u) as d:
                    tmp=np.full(shape,nod,dtype)
                    reproject(rasterio.band(d,1),tmp,dst_transform=tr,dst_crs='EPSG:3413',resampling=resamp,dst_nodata=nod,src_nodata=d.nodata)
                    m=(out==nod)&(tmp!=nod); out[m]=tmp[m]
                break
            except rasterio.errors.RasterioIOError as e:
                if '404' in str(e) or 'not exist' in str(e) or 'not recognized' in str(e): break
                time.sleep(2)
    return out
def terrain(cx,cy,half):
    """10 m grids around a point: height (Copernicus), true slope, aspect (grid azimuth, downslope), ice, water, tree"""
    n=int(2*half/G); tr=from_origin(cx-half,cy+half,G,G); sh=(n,n)
    xs=np.array([cx-half,cx+half,cx-half,cx+half,cx]); ys=np.array([cy-half,cy-half,cy+half,cy+half,cy])
    lo,la=tf(3413,4326).transform(xs,ys)
    lats=range(int(np.floor(la.min())),int(np.floor(la.max()))+1); lons=range(int(np.floor(lo.min())),int(np.floor(lo.max()))+1)
    f=lambda a,p,m,w:(p if a>=0 else m)+str(abs(a)).zfill(w)
    cu=[f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{f(a,"N","S",2)}_00_{f(o,"E","W",3)}_00_DEM/Copernicus_DSM_COG_10_{f(a,"N","S",2)}_00_{f(o,"E","W",3)}_00_DEM.tif' for a in lats for o in lons]
    wu=sorted({f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{f(a//3*3,"N","S",2)}{f(o//3*3,"E","W",3)}_Map.tif' for a in lats for o in lons})
    z=tile_read(cu,tr,sh,Resampling.cubic,-9999.); wc=tile_read(wu,tr,sh,Resampling.nearest,0,'uint8')
    z[z==-9999]=np.nan
    k=ps_scale(float(la[-1]))
    zs=ndi.gaussian_filter(np.nan_to_num(z,nan=float(np.nanmedian(z))),2.0)
    gy,gx=np.gradient(zs,G); gy=-gy   # gx east on grid, gy north on grid
    slope=np.degrees(np.arctan(k*np.hypot(gx,gy)))
    L,T=rgi(); b=sg.box(*sorted([lo.min()-.02,lo.max()+.02])[:1],la.min()-.02,lo.max()+.02,la.max()+.02)
    gl=[reproj(L[i],4326,3413) for i in T.query(b)]
    ice=rasterize([(g,1) for g in gl if not g.is_empty],sh,transform=tr,fill=0,dtype='uint8') if gl else np.zeros(sh,'uint8')
    snow=(wc==70)
    return dict(z=z,slope=slope.astype('f4'),gx=gx.astype('f4'),gy=gy.astype('f4'),ice=(ice==1)|snow,rgi=ice==1,water=wc==80,tree=wc==10,wc0=wc==0,tr=tr,k=k,half=half,cx=cx,cy=cy)
def mask(g,tr,sh): 
    return rasterize([(g,1)],sh,transform=tr,fill=0,dtype='uint8',all_touched=False)==1
def fstats(T,m):
    """mean slope, downslope azimuth, height, relief, ice and water share of a footprint"""
    gx=T['gx'][m].mean(); gy=T['gy'][m].mean(); z=T['z'][m]
    return dict(slope=float(T['slope'][m].mean()),az=float(np.degrees(np.arctan2(-gx,-gy))%360),z=float(np.nanmean(z)),relief=float(np.nanpercentile(z,97)-np.nanpercentile(z,3)) if np.isfinite(z).any() else np.nan,
        ice=float(T['ice'][m].mean()),water=float(T['water'][m].mean()),tree=float(T['tree'][m].mean()),n=int(m.sum()))
def source_from_whole(g,T):
    """frozen rule: cells of the avalanche outline in the top 35 % of its height range, slope >= 28 deg, joined to the highest such cell.
    The 35 % was set on 21 events with a published source area (median overlap 0.58, median area ratio 0.97); no height change was used"""
    m=mask(g,T['tr'],T['z'].shape)
    if m.sum()<100: return None
    z=np.where(m,T['z'],np.nan); hi,lo=np.nanpercentile(z,99.5),np.nanpercentile(z,0.5)
    c=m&(T['slope']>=28)&(z>=hi-SRC_FRAC*(hi-lo))
    c=ndi.binary_closing(c,iterations=2)&m
    lab,n=ndi.label(c)
    if n==0: return None
    best=None
    sizes=ndi.sum(c,lab,range(1,n+1)); tops=ndi.maximum(np.where(c,T['z'],-1e9),lab,range(1,n+1))
    ok=[i for i in range(n) if sizes[i]*G*G>=0.25*sizes.max()*G*G]
    i=max(ok,key=lambda i:tops[i])+1
    s=ndi.binary_fill_holes(lab==i)
    from rasterio.features import shapes
    P=[sg.shape(a) for a,v in shapes(s.astype('uint8'),mask=s,transform=T['tr']) if v==1]
    P=max(P,key=lambda p:p.area).simplify(8); return P
def ang(a,b): return abs((a-b+180)%360-180)
