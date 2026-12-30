"""Added AFTER the frozen scores were known. The frozen season rule put most Landsat 7/8 and Sentinel-2 images of Langtang in Oct-Jan,
when a neighbouring ridge shades much of the scar (seen only when figure 1 was drawn). Same measurement, spring images (day 60-140)."""
from measure import *
from sites import *
import measure
s='langtang_2026'; F=load(s); lon,lat=shapely.centroid(GEOM[s]).coords[0]; tl,ob=F['s2_tile_orbit']; b=(F['cx']-F['half'],F['cy']-F['half'],F['cx']+F['half'],F['cy']+F['half']); W={}
for w,q,a,z in [('P2S','LE07',19990701,20100630),('P4S','LC08',20150701,20260825),('P4S','S2',20150701,20260825)]:
    it=[i for i in s2_list(lon,lat) if i['tile']==tl and i['orbit']==ob] if q=='S2' else landsat_list(q,F['path'],F['row'])
    sc=[i for i in scored(q,it,F['cx'],F['cy'],F['epsg']) if int(i['date'])<20260826]; E,L=pick(sc,100,a,z,8); r=fetch(s,q,E+L,b,F['epsg']); print(w,q,[i['date'] for i in E],[i['date'] for i in L],sum(x is not None for x in r),flush=True)
    W[f'{w}|{q}']=[[dict(date=i['date']) for i in h] for h in (E,L)]
F['windows']=W; measure.load=lambda x:F; out={}
import glob
for w in ('P2S','P4S'):
    r=measure.run_window(s,w)
    for t,sel in [('all',None)]+[(x,r['sensor']==x) for x in np.unique(r['sensor'])]:
        q=score(r,sel=sel); q.pop('speeds'); out[f'{w}_{t}']=q; print(w,t,{k:round(q[k],3) for k in ('v','lo','hi','like_p95','like_median','percentile','smallest_visible','stable_sd','case_chip_share')},q['like_n'],q['case_pairs'],flush=True)
    for f in glob.glob(f'{CACHE}/img/{s}/*_ln*.npy'): os.remove(f)
json.dump(dict(res=out,images=W),open(CACHE+'/extras_spring.json','w'),indent=1)
# colour pictures for figure 1
sc=scored('LT05',landsat_list('LT05',141,40),F['cx'],F['cy'],F['epsg']); e=sorted([i for i in sc if int(i['date'])<19991231 and 80<=doy(i['date'])<=150 and i['cloud']<.1],key=lambda i:i['snow'])[:3]; print('TM',[(i['date'],round(i['snow'],2)) for i in e])
sc=scored('LC08',landsat_list('LC08',141,40),F['cx'],F['cy'],F['epsg']); l=sorted([i for i in sc if 80<=doy(i['date'])<=150 and i['cloud']<.1],key=lambda i:i['snow'])[:3]; print('OLI',[(i['date'],round(i['snow'],2)) for i in l])
for q,i,bs in ((('LT05',x,('B5','B4','B3')) for x in e)): [fetch(s,q,[i],b,F['epsg'],band=k) for k in bs]
for i in l: [fetch(s,'LC08',[i],b,F['epsg'],band=k) for k in ('B6','B5','B4')]
