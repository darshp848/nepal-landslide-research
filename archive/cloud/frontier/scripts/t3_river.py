# Run cell kept as it was run (needs env CS_WORKDIR for the cache folder)
import os,numpy as np,requests,rasterio,heapq,math
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
W=os.environ['CS_WORKDIR']; C=W+'/.cache/fr'
def dl(u,fn):
    if not os.path.exists(fn):
        r=requests.get(u,timeout=300,stream=True); r.raise_for_status()
        with open(fn,'wb') as f:
            for b in r.iter_content(1<<20): f.write(b)
    return fn
tiles=[(n,e) for n in (27,28) for e in (84,85)]
fs=[]
for n,e in tiles:
    nm=f'Copernicus_DSM_COG_10_N{n:02d}_00_E{e:03d}_00_DEM'
    fs.append(dl(f'https://copernicus-dem-30m.s3.amazonaws.com/{nm}/{nm}.tif',C+f'/{nm}.tif'))
pops={}
for k,u in {'con':'https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/NPL/npl_ppp_2020_UNadj_constrained.tif','unc':'https://data.worldpop.org/GIS/Population/Global_2000_2020/2020/NPL/npl_ppp_2020_UNadj.tif'}.items():
    try: pops[k]=dl(u,C+f'/pop_{k}.tif'); print(k,os.path.getsize(pops[k])/1e6)
    except Exception as ex: print(k,ex)
res=1/1200.  # 3 arc-sec
L,Rr,B,Tt=84.35,85.62,27.62,28.40
nx,ny=int(round((Rr-L)/res)),int(round((Tt-B)/res)); tf=from_origin(L,Tt,res,res)
srcs=[rasterio.open(f) for f in fs]; m,mt=merge(srcs,bounds=(L,B,Rr,Tt))
# minimum elevation per 3" cell keeps narrow gorges open
z30=m[0]; dem=np.empty((ny,nx),'f4'); reproject(z30,dem,src_transform=mt,src_crs='EPSG:4326',dst_transform=tf,dst_crs='EPSG:4326',resampling=Resampling.min)
# priority flood with parent pointers
par=np.full((ny,nx),-1,np.int64); done=np.zeros((ny,nx),bool); h=[]
for i in range(ny):
    for j in (0,nx-1): heapq.heappush(h,(float(dem[i,j]),i,j)); done[i,j]=True
for j in range(nx):
    for i in (0,ny-1):
        if not done[i,j]: heapq.heappush(h,(float(dem[i,j]),i,j)); done[i,j]=True
nb=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
while h:
    e,i,j=heapq.heappop(h)
    for di,dj in nb:
        a,b=i+di,j+dj
        if 0<=a<ny and 0<=b<nx and not done[a,b]:
            done[a,b]=True; par[a,b]=i*nx+j; heapq.heappush(h,(max(e,float(dem[a,b])),a,b))
def ij(lat,lon): return int((Tt-lat)/res),int((lon-L)/res)
i,j=ij(28.288,85.527); path=[(i,j)]
while par[i,j]>=0:
    i,j=divmod(int(par[i,j]),nx); path.append((i,j))
P=np.array(path); lat=Tt-(P[:,0]+.5)*res; lon=L+(P[:,1]+.5)*res
dx=np.r_[0,np.hypot(np.diff(lat)*111.2,np.diff(lon)*111.32*np.cos(np.radians(lat[1:])))]; km=np.cumsum(dx)
pl={'Rasuwagadhi':(28.279,85.379),'Timure':(28.262,85.362),'Syabrubesi':(28.163,85.343),'Betrawati':(27.975,85.185),'Devighat':(27.858,85.118),'Galchhi':(27.793,84.997),'Malekhu':(27.813,84.833),'Mugling':(27.856,84.558),'Devghat':(27.742,84.428)}
for k,(a,b) in pl.items():
    d=np.hypot((lat-a)*111.2,(lon-b)*98.3); q=d.argmin(); print(k,'river km %.1f'%km[q],'offset km %.2f'%d[q],'elev',dem[P[q,0],P[q,1]])
print(len(P),km[-1],lat[-1],lon[-1])
np.savez(C+'/river.npz',lat=lat,lon=lon,km=km,z=dem[P[:,0],P[:,1]],dem=dem,tf=np.array(tf)[:6])
print(open(C+'/fetch.log').read()[-300:])