"""Step 1: every dated northern failure with an outline, from public inventories; list its strips. Reads no heights."""
from common import *
import pandas as pd, datetime as dt
D=lambda s: pd.Timestamp(s).tz_localize(None).normalize()
ev=[]
def add(id,src,kind,geom,absent,present,ptype,lat_note='',vol=None,group=None):
    if not geom.is_valid: geom=geom.buffer(0)
    ev.append(dict(id=id,inventory=src,outline=kind,geom=geom,absent=absent,present=present,ptype=ptype,note=lat_note,volume_m3=vol))
# seismically detected events, mapped source areas
E=pd.read_csv(INV+'esec/Events.csv',encoding='latin1'); E.columns=['Eid']+list(E.columns[1:]); E['Eid']=pd.to_numeric(E.Eid,errors='coerce'); E=E.dropna(subset=['Eid']).set_index('Eid')
r,c=shp(INV+'esec/GIS_shapefiles.zip','event_outlines',enc='latin1')
best={}
f=[x[0] for x in r.fields[1:]]; print(f)
for s in r.shapeRecords():
    rec=list(s.record); eid=int(rec[-1]); nm=str(rec[0])
    if s.shape.points and nm in('Area_source','Area_source_best') and s.shape.bbox[3]>54: best[eid]=sg.shape(s.shape.__geo_interface__)
tot={}
for s in r.shapeRecords():
    rec=list(s.record)
    if s.shape.points and str(rec[0]).startswith('Area_total') and s.shape.bbox[3]>54: tot[int(rec[-1])]=sg.shape(s.shape.__geo_interface__)
for eid,g in best.items():
    t=D(E.loc[eid,'StartTime']); v=pd.to_numeric(E.loc[eid,'Volume'],errors='coerce')
    add(f'esec_{eid}','ESEC v4','source',g,t,t,str(E.loc[eid,'Type']),str(E.loc[eid,'Name']),None if pd.isna(v) else float(v))
for eid,g in tot.items():
    if eid not in best:
        t=D(E.loc[eid,'StartTime']); add(f'esec_{eid}','ESEC v4','whole',g,t,t,str(E.loc[eid,'Type']),str(E.loc[eid,'Name']))
json.dump({f'esec_{k}':reproj(v,4326,PS).buffer(0).wkt for k,v in tot.items()},open(WORK+'esec_totals.json','w'))
# the packet's own outlines
J=json.load(open(PKT+'cases.json'))
ptype={'karrat_2017':'rock slide','dickson_2023':'rock slide, rock and ice avalanche','tracyarm_2025':'rock slide, rock avalanche','hitardalur_2018':'rock slide','peters_2023':'rock and ice avalanche'}
for k,v in J.items():
    if v['centre'][1]<54 or k.startswith(('pws','stelias')): continue
    t=D(v['failure_utc']); add(k,'packet','source',sg.shape(v['geometry']),t,t,ptype.get(k,v.get('note','')),v.get('note',''),v.get('volume_m3'))
# Saint Elias
r,c=shp(INV+'stelias/StEliasRockAvalanches.zip')
for s in r.shapeRecords():
    q=s.record.as_dict(); d=str(q['EventDate']).strip()
    try:
        p=[pd.to_datetime(x.strip()) for x in d.split('-')]; a,b=p[0],p[-1]
    except Exception:
        a,b=pd.Timestamp(int(q['ImageYear'])-1,1,1),pd.Timestamp(int(q['ImageYear']),12,31)
    add(f"stelias_{q['RA']}",'Saint Elias','whole',reproj(sg.shape(s.shape.__geo_interface__),c,4326),a,b,'rock avalanche',str(q['Notes'])[:80])
# Prince William Sound (numbered from 0, as in the packet's cases.json)
r,c=shp(INV+'pws/RockAvalanches.zip')
for i,s in enumerate(r.shapeRecords()):
    q=s.record.as_dict(); a,b,x=[None if q[k] in(None,'') else pd.Timestamp(q[k]) for k in('Latest_Abs','Earliest_O','Date_of_Ev')]
    if x is not None: a=b=x
    if a is None: a=pd.Timestamp(int(q['Image_Year'])-1,1,1)
    if b is None: b=pd.Timestamp(int(q['Image_Year']),12,31)
    add(f'pws_{i}','Prince William Sound','whole',reproj(sg.shape(s.shape.__geo_interface__),c,4326),a,b,'rock avalanche',str(q['Notes'])[:80])
# Glacier Bay
r,c=shp(INV+'GLBA_RAinventory_1984-2020.zip')
for s in r.shapeRecords():
    q=s.record.as_dict()
    pdx=lambda x: pd.to_datetime(x,errors='coerce',dayfirst=not(str(x)[:4].isdigit()))  # file mixes ISO and day-first dates
    a=pdx(q['Not_visibl']); b=pdx(q['Visible'])
    y=q['Image_Year']
    if pd.isna(a): a=(b-pd.Timedelta(days=365)) if not pd.isna(b) else pd.Timestamp(int(y)-1,1,1) if y else None
    if pd.isna(b): b=pd.Timestamp(int(y),12,31) if y else a
    if a is None: continue
    if b<a: print('date order',q['OBJECTID'],q['Not_visibl'],q['Visible']); a,b=min(a,b),max(a,b)
    add(f"glba_{q['OBJECTID']}",'Glacier Bay','whole',reproj(sg.shape(s.shape.__geo_interface__),c,4326),a,b,'rock avalanche',str(q['Name']))
print(len(ev),'events with outlines north of 54 N')
# merge duplicates: outlines that touch and date windows within 20 days; keep mapped source outline first
rank={'packet':1,'ESEC v4':0,'Saint Elias':2,'Prince William Sound':2,'Glacier Bay':3}
ev.sort(key=lambda e:(e['outline']!='source',rank[e['inventory']]))
keep=[]
for e in ev:
    dup=None
    for k in keep:
        if abs(e['geom'].centroid.x-k['geom'].centroid.x)<0.3 and abs(e['geom'].centroid.y-k['geom'].centroid.y)<0.15:
            if e['absent']-pd.Timedelta(days=20)<=k['present'] and k['absent']-pd.Timedelta(days=20)<=e['present'] and reproj(e['geom'],4326,PS).distance(reproj(k['geom'],4326,PS))<300: dup=k;break
    if dup: dup.setdefault('also',[]).append(e['id']); dup.setdefault('others',[]).append(e['geom'])
    else: keep.append(e)
print(len(keep),'after merging')
S=requests.Session(); out=[]
for e in keep:
    e['also']=e.get('also',[])
    fail=e['absent']
    g=dict(e); g['geom']=e['geom'].wkt; g['others']=[o.wkt for o in e.get('others',[])]; g['absent']=str(e['absent'].date()); g['present']=str(e['present'].date())
    g['strips']=[]
    b=e['geom'].bounds
    for k in range(6):
        try:
            R=S.post(STAC,json=dict(collections=[COLL],bbox=[b[0]-.01,b[1]-.005,b[2]+.01,b[3]+.005],limit=500),timeout=60).json(); break
        except Exception as x: time.sleep(3)
    for ft in R['features']:
        p=ft['properties']; g['strips'].append(dict(id=ft['id'],date=p['datetime'][:10],url=ft['assets']['dem']['href'][:-8],geom=sg.shape(ft['geometry']).wkt,
            **{k:p[k] for k in p if k in('pgc:rmse','pgc:valid_area_matchtag_density','pgc:cloud_area_percent','pgc:avg_convergence_angle','pgc:is_lsf','pgc:is_xtrack')}))
    out.append(g)
json.dump(out,open(WORK+'candidates.json','w'))
rows=[]
for g in out:
    pre=sorted(s['date'] for s in g['strips'] if s['date']<g['absent'])
    ok=any((pd.Timestamp(b)-pd.Timestamp(a)).days>=350 for a in pre for b in pre)
    rows.append((g['id'],g['inventory'],g['outline'],g['absent'],g['present'],len(g['strips']),len(pre),pre[0] if pre else '',pre[-1] if pre else '',ok,g['ptype'][:40],g['note'][:30],','.join(g['also'])))
T=pd.DataFrame(rows,columns='id inventory outline absent present n_strips n_pre first last_pre pair_1yr ptype note also'.split()); T.to_csv(WORK+'candidates.csv',index=False)
print(T[T.absent>='2012'].to_string()); print('strip properties example',R['features'][0]['properties'].keys() if R['features'] else '')
