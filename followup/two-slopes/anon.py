from extract import *
from pyproj import Proj
rows=[]
with rio.open('data/radar/dem30.tif') as dem:
 for p in sites:
  k=p['patch_id'];g=sh.transform(sh.from_wkt(p['outline_wkt']),fwd,interleaved=False)
  x,y,X,Y=g.bounds;l,b=np.floor(np.array([x,y])/3)*3-402;top=b+3*np.ceil((Y+402-b)/3)
  beta=np.radians(float(p['facing_deg'])-Proj('EPSG:32645').get_factors(float(p['centre_lon']),float(p['centre_lat'])).meridian_convergence)
  raw=list(csv.DictReader(open(D/(k+'_windows.csv'))))
  for v in raw:
   if (k,v['i'],v['j']) not in [('P523','6','7'),('P179','0','1')] or v['mode']!='screened' or float(v['ncc'])<.7:continue
   ex,ny=int(v['x']),int(v['y']);lon=l+3*ex;lat=top-3*ny
   h=next(dem.sample([(lon,lat)]))[0];assert 3500<h<6500
   along=float(v['east'])*np.sin(beta)+float(v['north'])*np.cos(beta)
   rows.append(dict(site=k,band=v['band'][0],kind=v['kind'],x=(ex-30)//32,y=(ny-30)//32,z=round(h),cm=round(100*along)))
write('local_windows',rows)
print(len(rows))

