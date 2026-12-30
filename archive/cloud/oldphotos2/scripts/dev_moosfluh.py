"""Development only (not a test): Alps around Moosfluh, used to pick window size and band before freezing."""
from pipeline import *
import pickle,sys
lon,lat=8.035,46.405
pr=pathrows(lon,lat); print(pr)
P,R,_,epsg,_=pr[0]; cx,cy=pyproj.Transformer.from_crs(4326,epsg,always_xy=True).transform(lon,lat); cx,cy=round(cx/30)*30,round(cy/30)*30
half=15000; ter=terrain('dev',cx,cy,epsg,half+600); bn=(cx-half,cy-half,cx+half,cy+half); res={}
t=time.time(); print(epsg,cx,cy,'ice',ter['ice'].mean())
for sensor in ['LC08','LE07','LT05','S2']:
    items=s2_list(lon,lat) if sensor=='S2' else landsat_list(sensor,P,R)
    if sensor=='S2':
        from collections import Counter; print(Counter((i['orbit'],i['tile']) for i in items)); (o,tl),_=Counter((i['orbit'],i['tile']) for i in items if i['tile'].startswith(str(epsg-32600))).most_common(1)[0]; items=[i for i in items if i['orbit']==o and i['tile']==tl]
    sc=scored(sensor,items,cx,cy,epsg); c=season(sc,lat,25,320,sensor); rng={'LC08':(20130101,20211231),'LE07':(19990101,20091231),'LT05':(19880101,19991231),'S2':(20150101,20261231)}[sensor]
    E,L=pick(sc,c,*rng,n=4); print(sensor,len(sc),'centre doy',c,[ (s['date'],round(s['score'],2)) for s in E],[(s['date'],round(s['score'],2)) for s in L],round(time.time()-t))
    res[sensor]=(E,L)
    for band in ({'LT05':['B3','B4','B5'],'S2':['nir','red']}.get(sensor,['B8'])):
        r=fetch('dev',sensor,E+L,bn,epsg,band); print(sensor,band,sum(x is not None for x in r),round(time.time()-t),flush=True)
pickle.dump((res,epsg,cx,cy,half),open(CACHE+'/dev.pkl','wb'))
