"""Before/after Sentinel-2 chips with a coordinate grid and 100 m contours, to place each source outline. argv: id half_km [lat lon]"""
import os,sys,json,datetime as dt,requests,time
os.environ.setdefault('GDAL_CURL_CA_BUNDLE','/root/.ccr/ca-bundle.crt')
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='3',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
import numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from rasterio.enums import Resampling as R
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
W='./work/fvc/work/'; C={c['id']:c for c in json.load(open(W+'cand0.json'))}
OUT=os.environ.get('CHIP_OUT','')
def dem(lon0,lat0,h,wd,tr):
    out=np.full((h,wd),np.nan,'f4')
    for la in {int(np.floor(lat0-.05)),int(np.floor(lat0+.05))}:
        for lo in {int(np.floor(lon0-.08)),int(np.floor(lon0+.08))}:
            t=f"Copernicus_DSM_COG_10_{'N' if la>=0 else 'S'}{abs(la):02d}_00_{'E' if lo>=0 else 'W'}{abs(lo):03d}_00_DEM"
            try:
                with rasterio.open(f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{t}/{t}.tif') as d:
                    a=np.full((h,wd),np.nan,'f4'); reproject(rasterio.band(d,1),a,dst_transform=tr,dst_crs='EPSG:4326',dst_nodata=np.nan,resampling=Resampling.bilinear); out=np.where(np.isfinite(a),a,out)
            except Exception as e: pass
    return out
def scenes(lon,lat,a,b,n=60):
    r=requests.post('https://earth-search.aws.element84.com/v1/search',json=dict(collections=['sentinel-2-l2a'],intersects=dict(type='Point',coordinates=[lon,lat]),datetime=f'{a:%Y-%m-%dT00:00:00Z}/{b:%Y-%m-%dT00:00:00Z}',query={'eo:cloud_cover':{'lt':70}},limit=n),timeout=90)
    return r.json().get('features',[])
def chip(it,k,tr,h,wd,bands=1,rs=Resampling.bilinear):
    o=np.zeros((bands,h,wd),'f4')
    with rasterio.open('/vsicurl/'+it['assets'][k]['href']) as d:
        for b in range(bands): reproject(rasterio.band(d,b+1),o[b],dst_transform=tr,dst_crs='EPSG:4326',resampling=rs)
    return o
def best(L,key,tr,h,wd):
    s=[]
    for it in sorted(L,key=key)[:9]:
        try: q=chip(it,'scl',tr,h,wd,1,Resampling.nearest)[0]; bad=np.isin(q,[0,1,3,8,9,10]).mean(); sn=(q==11).mean(); s.append((bad*2+sn*.6+.15*sorted(L,key=key).index(it)/9,it,bad,sn))
        except Exception as e: pass
        if s and s[-1][2]<.05 and s[-1][3]<.15: break
    return min(s,key=lambda x:x[0]) if s else None
def main(id,hk=2.5,lat=None,lon=None,date=None):
    c=C[id]; lat=lat if lat is not None else c['lat']; lon=lon if lon is not None else c['lon']; d=(date or str(c['date'])); d=d+'-01' if len(d)==7 else d[:10]; d0=dt.datetime.strptime(d,'%Y-%m-%d')
    dy=hk/110.8; dx=hk/(111.32*np.cos(np.radians(lat))); n=640; tr=from_origin(lon-dx,lat+dy,2*dx/n,2*dy/n); m31=dt.timedelta(1)
    pre=scenes(lon,lat,d0-dt.timedelta(420),d0-m31); post=scenes(lon,lat,d0+m31*(32 if len(str(c['date']))==7 else 1),d0+dt.timedelta(420))
    T=lambda it:dt.datetime.strptime(it['properties']['datetime'][:10],'%Y-%m-%d')
    summer=lambda it: abs(((T(it).timetuple().tm_yday-(235 if lat>0 else 60)+182)%365)-182)
    B=best(post,lambda it:it['properties']['eo:cloud_cover']+summer(it)*.4,tr,n,n)
    if B: ref=T(B[1]).timetuple().tm_yday
    A=best(pre,lambda it:it['properties']['eo:cloud_cover']+(abs(((T(it).timetuple().tm_yday-ref+182)%365)-182) if B else summer(it))*.5,tr,n,n)
    z=dem(lon,lat,n,n,tr); fig,ax=plt.subplots(1,2,figsize=(15,7.7),layout='constrained'); ext=[lon-dx,lon+dx,lat-dy,lat+dy]
    for a,S,t in zip(ax,(A,B),('BEFORE','AFTER')):
        if S: im=chip(S[1],'visual',tr,n,n,3)/255; p=np.percentile(im[im>0],98) if (im>0).any() else 1; a.imshow(np.clip(np.moveaxis(im,0,-1)/max(p,.25),0,1)**.8,extent=ext,aspect='auto'); t+=f" {S[1]['properties']['datetime'][:10]} bad {S[2]:.2f} snow {S[3]:.2f}"
        cs=a.contour(np.linspace(ext[0],ext[1],n),np.linspace(ext[3],ext[2],n),z,np.arange(0,8800,100),colors='y',linewidths=.35); a.clabel(cs,cs.levels[::2],fontsize=6)
        a.plot(lon,lat,'c+',ms=12); a.set_title(f'{id} {c["date"]} {t}',fontsize=10); a.set_xticks(np.linspace(ext[0],ext[1],11)); a.set_yticks(np.linspace(ext[2],ext[3],11)); a.ticklabel_format(useOffset=False); a.tick_params(labelsize=7); a.xaxis.set_major_formatter('{x:.4f}'); a.yaxis.set_major_formatter('{x:.4f}'); a.grid(color='w',lw=.3,alpha=.5); a.set_aspect(1/np.cos(np.radians(lat)))
        if c.get('usgs_eid') and os.path.exists(W+'src.geojson'):
            import geopandas as gpd; g=gpd.read_file(W+'src.geojson'); g=g[g.Event_id==int(c['usgs_eid'])]; 
            if len(g): g.boundary.plot(ax=a,color='m',lw=1,aspect=None)
    fig.savefig(f'{W}{OUT}chip_{id}.png',dpi=80); plt.close(fig); print(id,'ok',A and A[1]['id'],B and B[1]['id'],flush=True)
if __name__=='__main__':
    a=sys.argv
    if a[1]=='list':
        from multiprocessing import Pool
        def g(x):
            try: main(*x)
            except Exception as e: print(x[0],'ERR',str(e)[:150],flush=True)
        J=json.load(open(a[2]))
        with Pool(3) as p: p.map(g,[tuple(j) for j in J],chunksize=1)
    else: main(a[1],float(a[2]),*(float(v) for v in a[3:5]))
