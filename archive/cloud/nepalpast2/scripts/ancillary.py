"""DEM (Copernicus GLO-30, AWS open data) slope + RGI7 glacier mask on a region grid. usage: ancillary.py OUTDIR RGIFILE"""
import sys,json,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lslib import *
from pyproj import CRS
from rasterio.warp import transform_bounds
from rasterio.features import rasterize
import geopandas as gpd, scipy.ndimage as nd
out,rgi=sys.argv[1:3]; m=json.load(open(out+'/meta.json')) if os.path.exists(out+'/meta.json') else json.load(open(out+'/grid.json'))
crs=CRS.from_epsg(m['epsg']); tr=rasterio.Affine(*m['transform']); h,w=m['h'],m['w']
b=transform_bounds(crs,4326,tr.c,tr.f+h*tr.e,tr.c+w*tr.a,tr.f,densify_pts=21)
dem=np.zeros((h,w),np.float32)
for la in range(int(np.floor(b[1])),int(np.floor(b[3]))+1):
    for lo in range(int(np.floor(b[0])),int(np.floor(b[2]))+1):
        n=f"Copernicus_DSM_COG_10_{'N' if la>=0 else 'S'}{abs(la):02d}_00_{'E' if lo>=0 else 'W'}{abs(lo):03d}_00_DEM"
        try:
            os.makedirs(out+'/../dem',exist_ok=True); fn=f'{out}/../dem/{n}.tif'
            if not os.path.exists(fn):
                r=requests.get(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif',timeout=120); r.raise_for_status(); open(fn,'wb').write(r.content)
            with rasterio.open(fn) as s:
                d=np.zeros((h,w),np.float32); reproject(s.read(1),d,src_transform=s.transform,src_crs=s.crs,dst_transform=tr,dst_crs=crs,resampling=Resampling.bilinear,dst_nodata=0)
                dem=np.where(d!=0,d,dem)
        except Exception as e: print('no tile',n,str(e)[:80])
ds=nd.gaussian_filter(dem,1); gy,gx=np.gradient(ds,30); slope=np.degrees(np.arctan(np.hypot(gx,gy)))
g=gpd.read_file(rgi,bbox=(b[0]-.05,b[1]-.05,b[2]+.05,b[3]+.05)).to_crs(crs)
ice=rasterize([(x,1) for x in g.geometry],(h,w),transform=tr,dtype=np.uint8) if len(g) else np.zeros((h,w),np.uint8)
np.savez_compressed(out+'/anc.npz',dem=dem,slope=slope.astype(np.float32),ice=ice)
print(out,dem.min(),dem.max(),'glaciers',len(g),'ice share',ice.mean())
