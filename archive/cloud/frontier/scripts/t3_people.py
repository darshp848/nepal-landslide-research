# Run cell kept as it was run (needs env CS_WORKDIR for the cache folder)
import numpy as np,rasterio,os,pandas as pd
from rasterio.windows import from_bounds
from rasterio.warp import reproject,Resampling
from scipy.spatial import cKDTree
W=os.environ['CS_WORKDIR']; C=W+'/.cache/fr'
r=np.load(C+'/river.npz'); lat,lon,km,z=r['lat'],r['lon'],r['km'],r['z']
from rasterio.transform import from_origin
L,Tt,res=84.35,28.40,1/1200.; tf=from_origin(L,Tt,res,res); dem=r['dem']
# channel level: running minimum downstream removes bridge and canopy bumps
zc=np.minimum.accumulate(z)
tree=cKDTree(np.c_[lat*111.2,lon*98.3])
anc_km=[0,22.5,25.5,37.6,69.4,87.5,105.7,207.3]; anc_t=[0,7.7,12,18,48,88,108,358]  # minutes, reported midpoints (event.md)
def people(popf,hmax,wmax=1.0):
    with rasterio.open(popf) as s:
        w=from_bounds(84.36,27.63,85.6,28.39,s.transform).round_offsets().round_lengths(); p=s.read(1,window=w).astype(float); t=s.window_transform(w); nd=s.nodata
    p[(p==nd)|(p<0)|~np.isfinite(p)]=0
    i,j=np.nonzero(p>0); lo=t.c+(j+.5)*t.a; la=t.f+(i+.5)*t.e
    d,q=tree.query(np.c_[la*111.2,lo*98.3])
    ii=((Tt-la)/res).astype(int); jj=((lo-L)/res).astype(int); hh=dem[ii,jj]-zc[q]
    k=(d<=wmax)&(hh<=hmax)&(km[q]<=207.3); return pd.DataFrame(dict(km=km[q][k],p=p[i,j][k]))
rows=[];cur=[]
for pn in ('con','unc'):
    for hmax in (10,20,30):
        D=people(C+f'/pop_{pn}.tif',hmax); D['t']=np.interp(D.km,anc_km,anc_t)
        b=np.histogram(D.km,bins=[0,22.4,37.7,69.5,87.6,105.8,129.2,172.7,207.4],weights=D.p)[0]; rows.append((pn,hmax,round(D.p.sum()),*b.round()))
        for need in (5,10,15):
            for a in range(0,121): cur.append((pn,hmax,need,a,D.p[D.t-a>=need].sum(),(np.clip(D.t-a-need,0,None)*D.p).sum()))
T=pd.DataFrame(rows,columns=['pop','h_m','total','above border','border-Syabru','Syabru-Betra','Betra-Devighat','Devighat-Galchhi','Galchhi-Malekhu','Malekhu-Mugling','Mugling-Devghat']); print(T.to_string())
V=pd.DataFrame(cur,columns=['pop','h_m','need_min','alarm_min','people_in_time','person_min']); V.to_csv('frontier/t3_people_in_time.csv',index=False); T.to_csv('frontier/t3_people_by_reach.csv',index=False)
for pn,h,n in [('con',20,10),('unc',20,10),('con',10,10),('con',30,10),('con',20,5),('con',20,15)]:
    s=V[(V['pop']==pn)&(V.h_m==h)&(V.need_min==n)].set_index('alarm_min').people_in_time
    print(pn,h,n,{a:int(s[a]) for a in (1,3,5,10,15,20,30,38,60)}, 'gain 38->3:',int(s[3]-s[38]),'->10:',int(s[10]-s[38]))