"""Ground geometry at the chosen coordinate. Terrain comparisons and robust phase checks."""
from summer import *
from pyproj import Proj
import rasterio
def main():
 lon,lat=Transformer.from_crs(32645,4326,always_xy=True).transform(310600,3176360)
 corr=Proj('EPSG:32645').get_factors(lon,lat).meridian_convergence
 out=[]
 with rasterio.open(root.parent/'data/radar/dem30.tif') as ds:
  i,j=ds.index(310600,3176360);w=rasterio.windows.Window(j-10,i-10,21,21)
  h=ds.read(1,window=w).astype(float);assert np.min(h)>3500
  iy,ix=np.indices(h.shape);x,y=ds.window_transform(w)*(ix+.5,iy+.5)
  xx=x-310600;yy=y-3176360
  for dist in [50,80,120,160,240]:
   m=np.hypot(xx,yy)<=dist
   u,v,z=np.linalg.lstsq(np.column_stack([xx[m],yy[m],np.ones(m.sum())]),h[m],rcond=None)[0]
   out.append(dict(radius=dist,n=m.sum(),grid_corr=rnd(corr),azimuth=rnd((np.degrees(np.arctan2(-u,-v))+corr)%360),slp=rnd(np.degrees(np.arctan(np.hypot(u,v)))),elev=rnd(z)))
 print(out);write('local_slope.csv',out)
 src={(v['track'],v['start']):v for v in read(D/'input_edges.csv')};rows=[]
 for r in read(D/'hot.csv'):
  g,s,raw,inc=chip(src[r['track'],r['start']])
  a,bg,mat,_=old.setup(idx,*g)
  i,j=int(r['i']),int(r['j']);d=distance_transform_edt(~a)*80;valid=np.isfinite(s)
  ring=(d>160)&(d<=480)&valid;z=mat[:,:,3]*1000
  south,east=np.gradient(z,80)
  asp=np.degrees(np.arctan2(-east,south));sl=np.degrees(np.arctan(np.hypot(east,south)))
  match=ring&(abs(z-z[i,j])<=75)&(abs(sl-sl[i,j])<=10)&(abs((asp-asp[i,j]+180)%360-180)<=35)
  e=robust(mat,bg&valid,s)
  def diff(m):return rnd(s[i,j]-np.median(s[m])) if m.sum()>=3 else ''
  r.update(far=rnd(e[i,j]),nmatch=match.sum(),matched=diff(match),vs_slope=diff(a&valid),raw=rnd(raw[i,j]-np.median(raw[ring])),local_az=rnd(asp[i,j]+corr),local_slope=rnd(sl[i,j]))
  rows.append(r)
 write('hot_check.csv',rows)
if __name__=='__main__':main()
