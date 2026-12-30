from pathlib import Path
import json,math,csv
import shapely as sh, numpy as np, rasterio as rio
from rasterio.features import geometry_window,rasterize
from pyproj import Transformer,Proj
D=Path(__file__).resolve().parent
pts=json.loads((D/'sites.json').read_text())
rows=[]
with rio.open('data/radar/dem30.tif') as ds:
 assert ds.crs.to_epsg()==32645
 for site in pts:
  k=site['patch_id'];proj=Proj('EPSG:32645')
  lon,lat=map(float,[site['centre_lon'],site['centre_lat']]);corr=proj.get_factors(lon,lat).meridian_convergence
  geom=sh.transform(sh.from_wkt(site['outline_wkt']),Transformer.from_crs(4326,32645,always_xy=True).transform,interleaved=False)
  w=geometry_window(ds,[geom],pad_x=5,pad_y=5);v=ds.read(1,window=w).astype(float);t=ds.window_transform(w)
  a=rasterize([geom],v.shape,transform=t).astype(bool)
  assert np.all((v>4000)&(v<7000))
  y,x=np.indices(v.shape);x=x*t.a;y=y*t.e
  X=np.column_stack([x[a],y[a],np.ones(a.sum())]);m,n,z=np.linalg.lstsq(X,v[a],rcond=None)[0]
  theta=(np.rad2deg(np.arctan2(-m,-n))+corr)%360;phi=np.rad2deg(np.arctan(np.hypot(m,n)))
  dy,dx=np.gradient(v,t.e,t.a)
  facing=(np.rad2deg(np.arctan2(-dx[a],-dy[a]))+corr)%360
  facing=(facing-theta+180)%360-180+theta
  print(k,'plane',theta,phi,'aspect quartiles',np.percentile(facing,[25,50,75]))
  for method,az,sl in [('patch',float(site['facing_deg']),float(site['mean_slope_deg'])),('regional',*({'P523':(19,37.7),'P179':(166,29.5)}[k])),('DEM',theta,phi)]:
   rows.append(dict(site=k,basis=method,az=round(az,3),slope=round(sl,3),q25=round(np.percentile(facing,25),2),q75=round(np.percentile(facing,75),2)))
with (D/'terrain.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

