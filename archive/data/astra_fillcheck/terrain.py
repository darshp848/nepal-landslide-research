import rasterio as rio,numpy as np,pandas as pd,glob
from rasterio.merge import merge
from rasterio.enums import Resampling
s=pd.read_csv('packet/fillcat/states.csv')
bounds=(84.40,27.79,86.60,28.8)
files=[rio.open(f) for f in sorted(glob.glob('raw/Cop*.tif'))]
z,t=merge(files,bounds=bounds,res=1/3600,dtype='float32')
z=z[0];print(z.shape,z.min(),z.max(),flush=True)
with rio.open('raw/cover.tif') as c:
 w=c.window(*bounds)
 cov=c.read(1,window=w,out_shape=z.shape,resampling=Resampling.mode)
dy,dx=np.gradient(z,30.78,27.23)
sl=np.degrees(np.arctan(np.hypot(dx,dy)))
r=[]
for a in s.itertuples():
 x,y=~t*(a.lon,a.lat); radius=np.sqrt(a.area_km2*1e6/np.pi)
 j,i=np.ogrid[int(y-radius/30.78):int(y+radius/30.78)+1,int(x-radius/27.23):int(x+radius/27.23)+1]
 mask=((i+.5-x)*27.23)**2+((j+.5-y)*30.78)**2<=radius**2
 ix=j[:,0][np.where(mask)[0]],i[0][np.where(mask)[1]]
 l=cov[ix]; zz=z[ix];ang=np.degrees(np.arctan2(-dx[ix].mean(),dy[ix].mean()))%360
 r.append([a.unit_id,zz.mean(),sl[ix].mean(),ang,zz.std(),(l==60).mean(),(l==70).mean(),np.isin(l,[10,20,30,40,90,95,100]).mean(),(l==10).mean()])
pd.DataFrame(r,columns='unit_id height slope dem_face relief bare snow vegetated trees'.split()).to_csv('out/terrain.csv',index=False,float_format='%.5f')
