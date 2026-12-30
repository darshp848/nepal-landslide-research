import sys
from pathlib import Path
mode=globals().get('mode','primary')
"""Pair candidate acquisitions without consulting the imagery or blind photo key."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import csv,json,math
from pathlib import Path
from datetime import date
import shapely as sh
import numpy as np
from pyproj import Transformer
D=Path('data/planet/regional')
P=Path('data/cloud/patches/patches_all/patches.csv')
proj=Transformer.from_crs(4326,32645,always_xy=True)
rows=[r for r in csv.DictReader(P.open(encoding='utf-8-sig')) if r['survives_any_year_left_out']=='yes' or r['too_close']=='no']
assert sum(r['kind']=='flagged' for r in rows)==195
patch=sh.transform(sh.from_wkt([r['outline_wkt'] for r in rows]),proj.transform,interleaved=False)
assert sh.is_valid(patch).all()
def sat(r):
    z=math.radians(r['satellite_azimuth'])
    return [math.sin(z)*r['view_angle'],math.cos(z)*r['view_angle']]
def season(r):
    dt=date.fromisoformat(r['acquired'][:10])
    return (dt-date(dt.year,10,1)).days
def catalog(year):
    scenes=[r for r in map(json.loads,(D/f'{year}.jsonl').read_text().splitlines()) if r['ground_control'] and r['download'] and all(r[k]!=None for k in ('sun_azimuth','sun_elevation','view_angle','satellite_azimuth'))]
    geom=sh.transform(sh.from_geojson([json.dumps(i['geometry']) for i in scenes]),proj.transform,interleaved=False)
    trees=sh.STRtree(geom)
    ids=trees.query(sh.buffer(patch,150),predicate='covered_by')
    eligible=[[] for _ in rows]
    for i,j in ids.T:eligible[i].append(scenes[j])
    print(year,len(scenes),len(ids.T))
    return eligible
if mode in ('earlier','verify'):
    a,b=catalog(2019),[u+v for u,v in zip(catalog(2023),catalog(2024))]
else:
    a,b=catalog(2019),catalog(2026)
bounds={'secondary':(14,5,12),'context':(55,20,60)}
days,look,light=bounds.get(mode,(14,2,8))
if mode=='repeat':first={r['patch']:r for r in csv.DictReader((D/'selection.csv').open())}
if mode=='verify':
    first={r['patch']:r for r in csv.DictReader((D/'earlier/selection.csv').open())}
    shortlisted={r['patch'] for r in csv.DictReader((D/'screen.csv').open()) if r['comparison']=='early' and r['result']=='OK' and float(r['loss'])>=.20}
    (D/'verify').mkdir(exist_ok=True)
filename={'verify':'verify/selection','primary':'selection','earlier':'earlier/selection'}.get(mode,mode)+'.csv'
out=[]
for r,u,v in zip(rows,a,b):
    if mode=='verify':
        if r['patch_id'] not in shortlisted:continue
        prev=first[r['patch_id']]
        def eligible_date(entry,ref):
            x=date.fromisoformat(entry['acquired'][:10]);y=date(int(ref[:4]),int(ref[4:6]),int(ref[6:8]))
            return x.year==y.year and abs((x-y).days)>=3
        u=[s for s in u if eligible_date(s,prev['old'])]
        v=[s for s in v if eligible_date(s,prev['new'])]
    z=dict(patch=r['patch_id'],kind=r['kind'],n19=len(u),n26=len(v),pairs=0,old='',new='',day_gap='',look_gap='',sun_gap='',cloud_max='',snow_max='')
    best=None
    for s in u:
        if mode=='repeat' and s['id'][:8]==first[r['patch_id']]['old'][:8]:continue
        day=season(s);sv=sat(s)
        for t in v:
            if mode=='repeat' and t['id'][:8]==first[r['patch_id']]['new'][:8]:continue
            dt=abs(season(t)-day)
            if dt>days:continue
            da=math.dist(sv,sat(t));sun=math.hypot((s['sun_azimuth']-t['sun_azimuth'])*.7,s['sun_elevation']-t['sun_elevation'])
            if da>look or sun>light:continue
            snow=max(i['snow_ice_percent'] if i['snow_ice_percent']!=None else 50 for i in (s,t))
            cl=max(s['cloud_cover'],t['cloud_cover'])
            cost=(da+.075*dt+.12*sun+6*cl+.02*snow,s['id'],t['id'])
            z['pairs']+=1
            if best==None or cost<best:
                best=cost
                z.update(old=s['id'],new=t['id'],day_gap=dt,look_gap=round(da,3),sun_gap=round(sun,2),cloud_max=cl,snow_max=snow)
    out.append(z)
if mode in ('earlier','verify'):
    out=[{('n23or24' if k=='n26' else k):v for k,v in row.items()} for row in out]
with (D/filename).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for group in ['flagged','quiet']:
    rr=[r for r in out if r['kind']==group];print(group,len(rr),sum(r['n19']>0 for r in rr),sum(r.get('n26',r.get('n23or24'))>0 for r in rr),sum(r['pairs']>0 for r in rr))
print('Distinct images',len(set(i[k] for i in out for k in ('old','new') if i[k])))
