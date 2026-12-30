"""Crop only the 30 m Copernicus DEM samples under the seven clips."""
from seven_compare import d,sites,read,write,math
import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import shapely as sh
from pyproj import Transformer
import rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from rasterio.features import rasterize
root=d.parent if d.name=='holdout' else d
fwd=Transformer.from_crs(4326,32645,always_xy=True).transform
rows=[];stat=[]
for k,s in sites.items():
 p=s['patch'];g=sh.transform(sh.from_wkt(p['outline_wkt']),fwd,interleaved=False)
 left,bottom,right,top=g.bounds
 width,height=np.ceil((np.array([right,top])+438-(np.floor(np.array([left,bottom])/3)*3-438))/3).astype(int)
 L=math.floor(left/3)*3-438
 T=math.floor(bottom/3)*3-438+height*3
 t=from_origin(L-96,T+96,24,24)
 cache=root/(k+'_elev.npy')
 if cache.is_file():e=np.load(cache)
 else:
  e=np.full((int(height/8)+9,int(width/8)+9),np.nan,'f4')
  y=int(float(p['centre_lat']));x=int(float(p['centre_lon']))
  for lon in ([84,85] if k=='P426' else [x]):
   tag=f'Copernicus_DSM_COG_10_N{y:02d}_00_E{lon:03d}_00_DEM'
   with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='35',GDAL_NUM_THREADS='1'),rasterio.open('https://copernicus-dem-30m.s3.amazonaws.com/'+tag+'/'+tag+'.tif') as src:
    temp=np.full_like(e,np.nan)
    reproject(rasterio.band(src,1),temp,dst_transform=t,dst_crs='EPSG:32645',dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1)
    e=np.where(np.isfinite(temp),temp,e)
  assert np.isfinite(e).all() and e.min()>2000
  np.save(cache,e)
 ref=rasterize([g],e.shape,transform=t).astype(bool)
 dy,dx=np.gradient(e,-24,24)
 diff=e[ref].mean()-float(p['mean_height_m'])
 bearing=np.rad2deg(np.arctan2(-dx[ref].mean(),-dy[ref].mean()))%360
 stat.append(dict(site=k,height_delta=diff,dem_bearing=bearing,catalogue_bearing=p['facing_deg'],n=ref.sum()))
 print(k,'height difference %.1f m, aspect %.1f vs'% (diff,bearing),p['facing_deg'],flush=True)
 for y in range(38,height-37,32):
  for x in range(38,width-37,32):
   j,i=round(x/8)+4,round(y/8)+4
   z=np.s_[i-2:i+2,j-2:j+2]
   rows.append(dict(site=k,x=x,y=y,height=e[z].mean(),gx=dx[z].mean(),gy=dy[z].mean()))
 if '--one' in sys.argv:break
if len(stat)==7:write('elevation.csv',rows);write('dem_check.csv',stat)
