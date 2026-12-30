"""Added AFTER the frozen scores were known; reported as extras, never used for a pass mark."""
from measure import *
from sites import *
out={}
r=run_window('chamoli_2021','CH',unmask_ice=True)
for t,sel in (('LC08',r['sensor']=='LC08'),('S2',r['sensor']=='S2')):
    q=score(r,ref='like',sel=sel); q.pop('speeds'); out['chamoli_vs_icy_like_'+t]=q; print(t,q['v'],q['like_p95'],q['percentile'],q['like_n'],flush=True)
# Langtang, Sentinel-2 carried on to the last clear winter before failure
F=load('langtang_2026'); s='langtang_2026'; c=F['season_centre_doy']['S2']; tl,ob=F['s2_tile_orbit']
sc=scored('S2',[i for i in s2_list(*[shapely.centroid(GEOM[s]).coords[0][k] for k in (0,1)]) if i['tile']==tl and i['orbit']==ob and int(i['date'])<20260826],F['cx'],F['cy'],F['epsg'])
L=sorted([i for i in sc if int(i['date'])>=20250601 and i['cloud']<=.35 and abs((doy(i['date'])-c+182)%365-182)<=40],key=lambda i:i['score'])[:6]; print('late',[(i['date'],round(i['score'],2)) for i in L],flush=True)
b=(F['cx']-F['half'],F['cy']-F['half'],F['cx']+F['half'],F['cy']+F['half']); fetch(s,'S2',L,b,F['epsg'])
E=F['windows']['P4|S2'][0]; F['windows']={'X|S2':[E,[dict(date=i['date']) for i in L]]}; load0=load
import measure; measure.load=lambda q:F
r=measure.run_window(s,'X'); q=score(r); q.pop('speeds'); out['langtang_S2_to_winter_2025_26']=dict(q,late=[i['date'] for i in L]); print(q)
# Langtang Landsat 8 alone, resampled range
r=np.load(f'{CACHE}/D_langtang_2026_P4.npz'); r={k:r[k] for k in r.files}
for x in ('LC08','S2'): q=score(r,sel=r['sensor']==x); q.pop('speeds'); out['langtang_P4_'+x]=q; print(x,{k:q[k] for k in ('v','lo','hi','like_p95','like_median','percentile','smallest_visible')})
json.dump(out,open(CACHE+'/extras.json','w'),indent=1)
