"""Step 3: like slopes (controls) for every site: same shape as the scar, turned to face downslope, matched on steepness, aspect, height, relief and ice.
Chosen from Copernicus heights, ice outlines and strip footprints only, so before any height change is seen."""
from geo import *
from shapely import wkt, affinity
import pandas as pd
LADDER=[dict(slope=6,az=45,z=300,relief=.35,ice=.25,ov=.2),dict(slope=8,az=60,z=450,relief=.45,ice=.35,ov=.35),
        dict(slope=10,az=90,z=600,relief=.6,ice=.5,ov=.5),dict(slope=12,az=180,z=900,relief=.8,ice=.5,ov=.5)]
WANT,ENOUGH,TRY=120,70,60000
TOT={k:wkt.loads(v) for k,v in json.load(open(WORK+'esec_totals.json')).items()}  # full avalanche outlines of the seismic events
def sub(T,g):
    x0,y0,x1,y1=g.bounds; H=T['cy']+T['half']; W=T['cx']-T['half']; n=T['z'].shape[0]
    c0,c1=int((x0-W)//G),int((x1-W)//G)+1; r0,r1=int((H-y1)//G),int((H-y0)//G)+1
    if c0<0 or r0<0 or c1>n or r1>n: return None
    m=rasterize([(g,1)],(r1-r0,c1-c0),transform=from_origin(W+c0*G,H-r0*G,G,G),fill=0,dtype='uint8')==1
    return slice(r0,r1),slice(c0,c1),m
def like_slopes(T,src,st,excl,inter,rng,want=WANT,enough=ENOUGH):
    """returns list of (polygon, stats, level). excl: cells that may not be used; inter: polygon where both strips have data footprints"""
    n=T['z'].shape[0]; W=T['cx']-T['half']; H=T['cy']+T['half']
    size=np.sqrt(src.area); smooth=lambda a: ndi.uniform_filter(a,int(max(3,size/G)))
    sx,sy=smooth(T['gx']),smooth(T['gy']); ssl=smooth(T['slope']); saz=np.degrees(np.arctan2(-sx,-sy))%360
    zf=np.nan_to_num(T['z'],nan=-9999); sz=smooth(zf); sic=smooth(T['ice'].astype('f4'))
    used=np.zeros((n,n),bool); got=[]; c=src.centroid
    ibad=~(rasterize([(inter,1)],(n,n),transform=T['tr'],fill=0,dtype='uint8')==1)
    bad=excl|ibad|~np.isfinite(T['z'])
    for lv,L in enumerate(LADDER):
        pre=(abs(ssl-st['slope'])<=L['slope']+3)&(np.abs((saz-st['az']+180)%360-180)<=min(180,L['az']+20))&(abs(sz-st['z'])<=L['z']+100)&(abs(sic-st['ice'])<=L['ice']+.15)&~bad
        I=np.flatnonzero(pre); 
        if len(I)==0: continue
        rng.shuffle(I); I=I[:TRY//4]
        for i in I:
            r,q=divmod(i,n); daz=(saz[r,q]-st['az']+180)%360-180
            g=affinity.translate(affinity.rotate(src,-daz,origin=(c.x,c.y)),W+(q+.5)*G-c.x,H-(r+.5)*G-c.y)
            s=sub(T,g)
            if s is None: continue
            a,b,m=s; k=m.sum()
            if k==0 or (bad[a,b]&m).any() or (used[a,b]&m).sum()>L['ov']*k: continue
            if abs(T['slope'][a,b][m].mean()-st['slope'])>L['slope'] or abs(T['ice'][a,b][m].mean()-st['ice'])>L['ice'] or T['water'][a,b][m].mean()>.05: continue
            z=T['z'][a,b][m]
            if abs(z.mean()-st['z'])>L['z']: continue
            rel=np.percentile(z,97)-np.percentile(z,3)
            if abs(rel-st['relief'])>L['relief']*st['relief']: continue
            az=float(np.degrees(np.arctan2(-T['gx'][a,b][m].mean(),-T['gy'][a,b][m].mean()))%360)
            if ang(az,st['az'])>L['az']: continue
            used[a,b]|=m
            got.append((g,dict(slope=float(T['slope'][a,b][m].mean()),az=az,z=float(z.mean()),relief=float(rel),ice=float(T['ice'][a,b][m].mean())),lv))
            if len(got)>=want: return got
        if len(got)>=enough: break
    return got
def failures_near(C,cen,sh,T,skip=None):
    e=np.zeros(sh,bool)
    for c in C:
        for w in [c['geom']]+c['others']:
            q=reproj(wkt.loads(w),4326,PS)
            if q.distance(cen)<14000: e|=mask(q.buffer(100),T['tr'],sh)
    for w in TOT.values():
        if w.distance(cen)<14000: e|=mask(w.buffer(100),T['tr'],sh)
    return e
if __name__=='__main__':
    S=parts('sites'); C=json.load(open(WORK+'candidates.json')); B={c['id']:c for c in C}
    sg_={s['url']:reproj(wkt.loads(s['geom']),4326,PS).buffer(0) for c in C for s in c['strips']}
    k,nk=int(sys.argv[1]),int(sys.argv[2]); F=WORK+f'controls_part{k}.json'; out=json.load(open(F)) if os.path.exists(F) else {}
    for id,d in sorted(S.items(),key=lambda q:({'dev':0,'proof':1,'case':2}[q[1]['role']],q[0]))[k::nk]:
        if d['status']!='ok' or id in out: continue
        T=pickle.load(open(WORK+f'terrain/{id}.pkl','rb')); sh=T['z'].shape; src=wkt.loads(d['src'])
        rng=np.random.default_rng(int(hashlib.sha256(id.encode()).hexdigest()[:8],16))
        cen=src.centroid; excl=failures_near(C,cen,sh,T); excl|=mask(src.buffer(200),T['tr'],sh)
        inter=sg_[d['pair']['s1']].intersection(sg_[d['pair']['s2']]).buffer(-50).intersection(sg.box(cen.x-6900,cen.y-6900,cen.x+6900,cen.y+6900))
        sets={}
        if d['role']=='case':
            st={k:d[k] for k in('slope','az','z','relief','ice')}
            sets['scar']=(src,st)
        else:   # proof and tuning sites: square test patches, 300 m and 150 m, on ice-free and ice-covered steep ground
            for ic in(0,1):
                ok=(T['slope']>=30)&(T['slope']<=45)&~excl&~T['water']&(T['ice']==bool(ic))&(rasterize([(inter,1)],sh,transform=T['tr'],fill=0,dtype='uint8')==1)
                I=np.flatnonzero(ok); 
                if len(I)<500: continue
                for q in rng.choice(I,4000):
                    r,c=divmod(q,sh[1]); x=T['cx']-T['half']+(c+.5)*G; y=T['cy']+T['half']-(r+.5)*G; h=150*T['k']
                    g=affinity.rotate(sg.box(x-h,y-h,x+h,y+h),-float(np.degrees(np.arctan2(-T['gx'][r,c],-T['gy'][r,c]))))
                    s=sub(T,g)
                    if s is None or (excl[s[0],s[1]]&s[2]).any(): continue
                    st=fstats(T,mask(g,T['tr'],sh))
                    if 30<=st['slope']<=45 and abs(st['ice']-ic)<=.2 and st['water']==0 and inter.contains(g):
                        name='ice' if ic else 'rock'
                        sets[name+'300']=(g,{k:st[k] for k in('slope','az','z','relief','ice')})
                        g2=affinity.scale(g,.5,.5); s2=fstats(T,mask(g2,T['tr'],sh)); sets[name+'150']=(g2,{k:s2[k] for k in('slope','az','z','relief','ice')}); break
        out[id]={}
        for n,(g,st) in sets.items():
            L=like_slopes(T,g,st,excl,inter,rng)
            out[id][n]=dict(src=g.wkt,st=st,controls=[dict(poly=shapely.to_wkt(p,rounding_precision=1),level=l,**{k:round(v,2) for k,v in s.items()}) for p,s,l in L])
            print(id,n,len(L),'level',max([l for _,_,l in L],default=None),flush=True)
        json.dump(out,open(F,'w'))
    print('DONE')
