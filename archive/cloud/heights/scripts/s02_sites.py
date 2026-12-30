"""Step 2: source outlines, site terrain, group (sorted before measuring), and the strip pair for each case and each proof site.
Reads Copernicus heights, glacier outlines, land cover, and the strips' MASK layers only. No dated strip height is read."""
from geo import *
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
os.makedirs(WORK+'terrain',exist_ok=True)
C=json.load(open(WORK+'candidates.json')); J=json.load(open(PKT+'cases.json'))
from shapely import wkt
HALF=7000.
def get_terrain(id,cx,cy,half=HALF):
    p=WORK+f'terrain/{id}.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    T=terrain(cx,cy,half); pickle.dump(T,open(p,'wb')); return T
ALL=[]  # every known failure outline, any date
for c in C:
    for w in [c['geom']]+c['others']: ALL.append((c['id'],c['absent'],reproj(wkt.loads(w),4326,PS)))
# ---- pick sites
rng=np.random.default_rng(20261224)
cases=[c for c in C if c['absent']>='2012-06-01' and c['ptype']!='lahar']
old=[c for c in C if c['absent']<'2010-01-01' and c['id'].split('_')[0] in('stelias','pws','glba') and len(c['strips'])>=6]
case_xy=[reproj(wkt.loads(c['geom']),4326,PS).centroid for c in cases]
old=[c for c in old if min(reproj(wkt.loads(c['geom']),4326,PS).centroid.distance(p) for p in case_xy)>2500]
pick=[]; used=[]
for pre,n in(('stelias',7),('pws',5),('glba',3)):
    L=[c for c in old if c['id'].startswith(pre)]; rng.shuffle(L); k=0
    for c in L:
        q=reproj(wkt.loads(c['geom']),4326,PS).centroid
        if all(q.distance(u)>6000 for u in used): pick.append(c); used.append(q); k+=1
        if k==n: break
dev={pick[0]['id'],pick[7]['id'],pick[-1]['id']}
print('dev sites',dev,'proof sites',[c['id'] for c in pick if c['id'] not in dev])
def season(d): return 7<=int(d[5:7])<=10
def doyd(a,b):
    x=abs(pd.Timestamp(a).dayofyear-pd.Timestamp(b).dayofyear); return min(x,365-x)
def readmask(s,x0,y0,x1,y1,n):
    r={}
    for k in('bitmask','matchtag'):
        for t in range(4):
            try:
                with rasterio.open('/vsicurl/'+s['url']+f'_{k}.tif') as d:
                    r[k]=d.read(1,window=from_bounds(x0,y0,x1,y1,d.transform),out_shape=(n,n),boundless=True,fill_value=1 if k=='bitmask' else 0,resampling=Resampling.nearest)
                break
            except Exception as e: err=repr(e); time.sleep(2)
        if k not in r: return None
    return (r['bitmask']==0)&(r['matchtag']>0)
def choose_pair(strips,src,T,st,after,before,excl):
    """frozen pair rule. Quality is judged on like slopes around the scar, never on the scar itself."""
    cen=src.centroid; h=4000.
    S=[s for s in strips if (after is None or s['date']>after) and s['date']<before]
    foot=src.buffer(200)
    S=[s for s in S if reproj(wkt.loads(s['geom']),4326,PS).buffer(0).contains(foot)]
    if len(S)<2: return None,len(S),[]
    # like-slope mask, 20 m
    r0=int((T['cy']+T['half']-(cen.y+h))/G); c0=int((cen.x-h-(T['cx']-T['half']))/G); n=int(2*h/G)
    sl=T['slope'][r0:r0+n,c0:c0+n]; ic=T['ice'][r0:r0+n,c0:c0+n]; ex=excl[r0:r0+n,c0:c0+n]
    like=(abs(sl-st['slope'])<=8)&~ex&~T['water'][r0:r0+n,c0:c0+n]
    if 0.2<=st['ice']<=0.8: pass
    else: like&=(ic==(st['ice']>0.5))
    if like.sum()<2000: like=(abs(sl-st['slope'])<=12)&~ex
    like=like[::2,::2]
    b=(cen.x-h,cen.y-h,cen.x+h,cen.y+h)
    with ThreadPoolExecutor(8) as X: M=list(X.map(lambda s: readmask(s,*b,n//2),S))
    M=[None if m is None else m[:like.shape[0],:like.shape[1]] for m in M]
    P=[]
    for i in range(len(S)):
        for j in range(len(S)):
            if M[i] is None or M[j] is None: continue
            dt=(pd.Timestamp(S[j]['date'])-pd.Timestamp(S[i]['date'])).days
            if dt<350: continue
            F=float((M[i]&M[j])[like].mean()); dd=doyd(S[i]['date'],S[j]['date'])
            tier=0 if season(S[i]['date']) and season(S[j]['date']) and dd<=45 else 1 if dd<=45 else 2 if dd<=90 else 3
            gap=(pd.Timestamp(before)-pd.Timestamp(S[j]['date'])).days if before<'2029' else 0
            P.append(dict(t1=S[i]['date'],t2=S[j]['date'],s1=S[i]['url'],s2=S[j]['url'],id1=S[i]['id'],id2=S[j]['id'],dt=dt,F=round(F,3),doy=dd,tier=tier,gap=gap,score=round(dt/365.25-0.5*gap/365.25,3)))
    if not P: return None,len(S),[]
    good=[p for p in P if p['F']>=0.5]
    if good: best=sorted(good,key=lambda p:(p['tier'],-p['score'],-p['F'],p['id1'],p['id2']))[0]
    else:
        best=sorted(P,key=lambda p:(-p['F'],p['tier'],p['id1'],p['id2']))[0]
        if best['F']<0.2: return None,len(S),P
    best=dict(best,quality='good' if best['F']>=0.5 else 'low'); return best,len(S),P
def group(c,ice,area):
    """sorted before any measurement: the published type of the event decides; where only an inventory entry exists, the mapped ice cover of the source decides"""
    p=c['ptype'].lower(); big=area>=1e5 or (c['volume_m3'] or 0)>=1e6
    if c['inventory'] in('ESEC v4','packet'):
        if p.startswith('rock slide'): return 'deep rock slide' if big else 'smaller rock fall'
        if 'ice' in p.split() or 'glacier' in p: return 'ice or ice-and-rock'
        return 'deep rock slide' if big else 'smaller rock fall'
    if ice>=0.3: return 'ice or ice-and-rock'
    return 'deep rock slide' if big else 'smaller rock fall'
out=[]; led=[]
def do(c,role):
    g=reproj(wkt.loads(c['geom']),4326,PS).buffer(0); cen=g.centroid
    T=get_terrain(c['id'],cen.x,cen.y); sh=T['z'].shape
    kind=c['outline']; src=g if kind=='source' else source_from_whole(g,T)
    if src is None: return dict(id=c['id'],role=role,status='no usable source outline (no part of the avalanche outline steeper than 28 deg)')
    if src.geom_type!='Polygon': src=max(src.geoms,key=lambda p:p.area)
    m=mask(src,T['tr'],sh); area=float(src.area/T['k']**2)
    if m.sum()<50: return dict(id=c['id'],role=role,status='source too small')
    st=fstats(T,m); 
    r=np.radians(st['az']); v=np.array(src.exterior.coords)@np.array([np.sin(r),np.cos(r)]); L=float((v.max()-v.min())/T['k'])
    base=dict(id=c['id'],role=role,inventory=c['inventory'],outline=kind,also=c['also'],absent=c['absent'],present=c['present'],ptype=c['ptype'],note=c['note'],volume_m3=c['volume_m3'],
        area_m2=round(area),length_m=round(L),**{k:round(v,3) for k,v in st.items()},lon=wkt.loads(c['geom']).centroid.x,lat=wkt.loads(c['geom']).centroid.y,src=src.wkt,group=group(c,st['ice'],area))
    if role=='case' and (area<15000 or L<120): return dict(base,status='source too small')
    excl=np.zeros(sh,bool)
    for i,d,q in ALL:
        if q.distance(cen)<12000: excl|=mask(q.buffer(100),T['tr'],sh)
    after=None
    if role=='case':
        ds=[d for i,d,q in ALL if i!=c['id'] and d<c['absent'] and q.distance(src)<1 and q.intersection(src).area>0.05*src.area]
        after=max(ds) if ds else None
        if after: 
            pr=[x['present'] for x in C if x['absent']==after]; after=max(pr+[after])
    best,ns,P=choose_pair(c['strips'],src,T,st,after,c['absent'] if role=='case' else '2030-01-01',excl)
    base.update(earlier_failure=after,n_strips_ok=ns,n_pairs=len(P),pair=best)
    base['strips_ok']=sorted({p['id1'] for p in P}|{p['id2'] for p in P})
    base['status']='ok' if best else ('fewer than two earlier strips cover the scar' if ns<2 else 'no pair a year apart' if not P else 'no pair with 20 % valid like slopes')
    return base
if __name__=='__main__':
    todo=[(c,'case') for c in cases]+[(c,'dev' if c['id'] in dev else 'proof') for c in pick]
    k,nk=int(sys.argv[1]),int(sys.argv[2]); todo=todo[k::nk]; F=WORK+f'sites_part{k}.json'; done=json.load(open(F)) if os.path.exists(F) else {}
    for c,role in todo:
        if c['id'] in done: continue
        t=time.time()
        try: done[c['id']]=do(c,role)
        except Exception as e:
            import traceback; traceback.print_exc(); done[c['id']]=dict(id=c['id'],role=role,status='error '+repr(e)[:200])
        d=done[c['id']]; p=d.get('pair') or {}
        print(c['id'],role,d['status'],d.get('area_m2'),d.get('length_m'),d.get('slope'),d.get('ice'),d.get('group'),p.get('t1'),p.get('t2'),p.get('F'),p.get('tier'),round(time.time()-t,1),flush=True)
        json.dump(done,open(F,'w'))
    print('DONE')
