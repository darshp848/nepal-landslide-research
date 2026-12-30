"""Step 4: do the links removed in way out (c) match what was reported lost? Bridges (Dept of Roads list with positions, HOT export; press list for
Budhi Gandaki) and roads (Copernicus EMSR927 grading). Writes data/bridge_check.csv, data/road_check.csv, data/check.json."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
import zipfile,csv
from shapely.geometry import shape
MATCH=150
def emsr():
    F={'AOI01':'EMSR927_AOI01_GRA_PRODUCT_v1','AOI02':'EMSR927_AOI02_GRA_PRODUCT_v2','AOI03':'EMSR927_AOI03_GRA_MONIT01_v1','AOI05':'EMSR927_AOI05_GRA_MONIT01_v2'}
    road=[];brd=[];ev=[];aoi=[]; f=lambda a:np.column_stack(TR.transform(a[:,0],a[:,1]))
    for k,z in F.items():
        Z=zipfile.ZipFile(R+'/data/%s.zip'%z)
        for n in Z.namelist():
            if not n.endswith('.json'): continue
            for q in json.loads(Z.read(n))['features']:
                if q['geometry'] is None: continue
                g=shapely.transform(shapely.force_2d(shape(q['geometry'])),f); p=q['properties']; d=p.get('damage_gra')
                if 'transportationL' in n and p['obj_type'].startswith('211'): road.append((k,g,d))
                elif 'transportation' in n and p['obj_type'].startswith('214'): brd.append((k,g,d))
                elif 'observedEvent' in n: ev.append((k,g.buffer(0)))
                elif 'areaOfInterest' in n: aoi.append((k,g.buffer(0)))
    return road,brd,ev,aoi
def crossings(net,Z,hand,T):
    """mapped links that way out (c) can lose at a bridge: bridges, and ways crossing a mapped river"""
    out=[]
    for w,q in net['ways'].items():
        if not(q['bridge'] or q['cross']): continue
        ends=[]
        for p in(q['first'],q['last']):
            c,r=(~T)*tuple(p); c,r=int(c),int(r); ends.append((r,c) if 0<=r<NY and 0<=c<NX else None)
        low={h:any(e is not None and Z[h][0][e] for e in ends) for h in C['heights_m']}
        out.append(dict(way=w,line=q['line'],cross=q['cross'],bridge=q['bridge'],low=low,name=q['tags'].get('name:en') or q['tags'].get('name') or '',hw=q['tags']['highway'],end_h=min([float(hand[e]) for e in ends if e] or [np.nan])))
    return out
if __name__=='__main__':
    road,brd,ev,aoi=emsr(); H=json.load(open(R+'/data/hot_hot_flood_npl_bridge_damage.geojson'))['features']
    rep=[(f['properties']['name'],f['properties']['status'],np.array(TR.transform(*f['geometry']['coordinates'][:2]))) for f in H]; seen=set(); rows=[]; rr=[]; ex=[]
    for i,s in enumerate(C['settlements']):
        g=pickle.load(open(R+'/data/ground_%02d.pkl'%i,'rb')); x,y,T=window(s); X=crossings(g['net'],g['Z'],g['hand'],T); now=osm(i,'now')['way']
        for n,st,p in rep:
            if n in seen or max(abs(p[0]-x),abs(p[1]-y))>HALF: continue
            seen.add(n); d=[q['line'].distance(Point(p)) for q in X]; k=int(np.argmin(d)) if d else -1; m=X[k] if d and d[k]<=MATCH else None; w=now.get(m['way']) if m else None
            rows.append(dict(settlement=s['name'],bridge=n,reported=st,source='Dept of Roads list, HOT export',osm_way=m['way'] if m else '',match_m=round(d[k]) if d else '',R1_removed=int(bool(m) and (m['cross'] or m['low'][20])),**{'R2_low_%d'%h:int(bool(m) and m['low'][h]) for h in C['heights_m']},lowest_end_above_river_m=round(m['end_h'],1) if m else '',osm_now='' if not m else 'gone' if w is None else 'destroyed tag' if any(a.startswith('destroyed:') for a in w['tags']) else 'still mapped'))
        for h in C['heights_m']:
            a={}
            for k,L,d in road:
                if not L.intersects(shapely.box(x-HALF,y-HALF,x+HALF,y+HALF)): continue
                for l in(L.geoms if hasattr(L,'geoms') else [L]):
                    m=max(1,int(l.length/10)); P=shapely.get_coordinates(shapely.line_interpolate_point(l,(np.arange(m)+.5)/m,normalized=True)); c,r=(~T)*(P[:,0],P[:,1]); c=np.floor(c).astype(int);r=np.floor(r).astype(int); ok=(c>=0)&(r>=0)&(c<NX)&(r<NY)&(np.hypot(P[:,0]-x,P[:,1]-y)<=C['radius_m'])
                    z=g['Z'][h][0][r[ok],c[ok]]; u=l.length/m/1000; e=a.setdefault(d,[0,0]); e[0]+=z.sum()*u; e[1]+=(~z).sum()*u
            if a: rr.append(dict(settlement=s['name'],height=h,**{('in_' if j==0 else 'out_')+k.replace(' ','_').lower()+'_km':round(v[j],3) for k,v in a.items() for j in(0,1)}))
            E=unary_union([q for k,q in ev]); A=unary_union([q for k,q in aoi]); box=Point(x,y).buffer(C['radius_m']).intersection(A)
            if box.area>5e5 and E.intersects(box):
                em=rasterize([(E,1)],(NY,NX),transform=T).astype(bool); bm=rasterize([(box,1)],(NY,NX),transform=T).astype(bool); fz=g['Z'][h][0]
                ex.append(dict(settlement=s['name'],height=h,flooded_ha=round(float((em&bm).sum()/100),1),zone_ha=round(float((fz&bm).sum()/100),1),both_ha=round(float((em&fz&bm).sum()/100),1),p95_height_of_flooded=round(float(np.percentile(g['hand'][em&bm],95)),1)))
        if s['valley']=='B': print(s['name'],[(q['way'],q['name'],q['hw'],q['cross'],[round(v,4) for v in BK.transform(*q['line'].centroid.coords[0])][::-1],round(q['line'].length),q['low'],round(q['end_h'],1)) for q in X])
    json.dump(dict(rows=rows,roads=rr,extent=ex),open(R+'/data/check.json','w'),indent=1)
    for r in rows: print({k:v for k,v in r.items() if k!='source'})
    for r in rr: print(r)
    for r in ex: print(r)
