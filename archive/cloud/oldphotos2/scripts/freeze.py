"""Freeze step: choose images, like slopes and stable patches for every site. Nothing here measures motion."""
from sites import *
import sys, shapely.affinity
def day_before(d): return int((dt.datetime.strptime(d,'%Y%m%d')-dt.timedelta(days=1)).strftime('%Y%m%d'))
def windows(s):
    end=day_before(FAIL[s])
    if s=='langtang_2026': return {'P1':(['LT05'],*PERIODS['P1'],8),'P2':(['LT05','LE07'],*PERIODS['P2'],8),'P3':(['LE07','LC08'],*PERIODS['P3'],8),'P4':(['LC08','S2'],PERIODS['P4'][0],end,8)}
    w={'W10':(['LE07','LC08','S2'],end-100000,end,6),'P1':(['LT05'],*PERIODS['P1'],6),'P2':(['LT05','LE07'],*PERIODS['P2'],6)}
    if s=='chamoli_2021': w={'CH':(['LC08','S2'],20150101,end,8),**w}
    return w
def build(s):
    p=f'{CACHE}/frozen_{s}.json'
    if os.path.exists(p): return json.load(open(p))
    z=setup(s); cx,cy,half,epsg=z['cx'],z['cy'],z['half'],z['epsg']; ter=terrain(s,cx,cy,epsg,half+900); poly=z['poly']; step=max(STEP,math.sqrt(poly.area/100)); st=slope_stats(ter,poly_points(poly,step))
    W=windows(s); need=sorted({q for v in W.values() for q in v[0]}); sc={};cen={};bn=(cx-half,cy-half,cx+half,cy+half); S2o=None
    for q in need:
        if q=='S2':
            it=[i for i in s2_list(z['lon'],z['lat']) if i['tile'][:2]==f'{epsg-32600:02d}' and int(i['date'])<int(FAIL[s])]
            if not it: continue
            a=scored('S2',it,cx,cy,epsg); c=Counter((i['item']['tile'],i['item']['orbit']) for i in a if i['cloud']<=.2 and i['fill']<=.35)
            if not c: continue
            S2o=c.most_common(1)[0][0]; sc[q]=[i for i in a if (i['item']['tile'],i['item']['orbit'])==S2o]
        else: sc[q]=scored(q,[b for b in landsat_list(q,z['path'],z['row']) if int(lname(b)[1])<int(FAIL[s])],cx,cy,epsg)
        cen[q]=season(sc[q],z['lat'],st['slope'],st['aspect'],q)
    P={}
    for w,(sens,a,b,n) in W.items():
        for q in sens:
            if q not in sc: continue
            E,L=pick(sc[q],cen[q],a,b,n)
            if E: P[f'{w}|{q}']=[E,L]
    al={}
    for k,(E,L) in P.items():
        for i in E+L: al[(k.split('|')[1],i['date'])]=i
    bad=set(); cov=None
    for q in need:
        pk=[i for (a,_),i in al.items() if a==q]
        for i,r in zip(pk,fetch(s,q,pk,bn,epsg,workers=4)):
            if r is None: bad.add((q,i['date'])); continue
        g=[f"{CACHE}/img/{s}/{q}_{i['date']}_{BAND[q]}" for i in pk if (q,i['date']) not in bad]
        # ground that this sensor sees in most of its chosen images
        if g:
            acc=0
            for x in g:
                m=json.load(open(x+'.json')); a=np.load(x+'.npy',mmap_mode='r'); k=int(60/m['res']); acc=acc+cv2.resize((np.asarray(a[::k,::k])>0).astype(np.float32),(int(2*half/60),)*2,interpolation=cv2.INTER_NEAREST)
            v=acc/len(g)>.5; cov=v if cov is None else cov&v
    P={k:[[i for i in H if (k.split('|')[1],i['date']) not in bad] for H in v] for k,v in P.items()}
    # like slopes: the case outline moved, unrotated, to places of like steepness, aspect, height and ice
    res=30.; r=int(max(poly.bounds[2]-poly.bounds[0],poly.bounds[3]-poly.bounds[1])/2/res)+2; c=poly.centroid; yy,xx=np.mgrid[-r:r+1,-r:r+1]; K=shapely.contains_xy(poly,c.x+xx*res,c.y-yy*res).astype(np.float32); K/=K.sum(); f=lambda a:cv2.filter2D(np.nan_to_num(a).astype(np.float32),-1,K,borderType=cv2.BORDER_REFLECT)
    M={k:f(ter[k]) for k in ('slope','H','ice','de','dn')}; g=np.hypot(ter['de'],ter['dn']); coh=np.hypot(M['de'],M['dn'])/np.maximum(f(g),1e-6); asp=np.degrees(np.arctan2(M['de'],M['dn']))%360; low=f((ter['H']<=2).astype(np.float32))
    n=M['slope'].shape[0]; X0,Y0=ter['meta'][:2]; I,J=np.mgrid[0:n,0:n]; E_=X0+(J+.5)*res; N_=Y0-(I+.5)*res; lim=half-1500; ok=(abs(E_-cx)<lim)&(abs(N_-cy)<lim)&(low==0)&(np.hypot(E_-cx,N_-cy)<(60000 if s=='langtang_2026' else 25000)); ci=np.clip(((N_*0+(cy+half)-N_)/60).astype(int),0,cov.shape[0]-1); cj=np.clip(((E_-(cx-half))/60).astype(int),0,cov.shape[1]-1); ok&=cov[ci,cj]
    keep=shapely.unary_union([poly]+z['extra']).buffer(500); rng=np.random.default_rng(20261224); D=math.hypot(poly.bounds[2]-poly.bounds[0],poly.bounds[3]-poly.bounds[1])*.75
    def choose(mask,N,have):
        idx=np.argwhere(mask); rng.shuffle(idx); out=list(have)
        for i,j in idx:
            if len(out)>=N: break
            e,q=E_[i,j],N_[i,j]
            if out and min((e-a)**2+(q-b)**2 for a,b in out)<D*D: continue
            if keep.intersects(shapely.affinity.translate(poly,e-c.x,q-c.y)): continue
            out.append((float(e),float(q)))
        return out
    target,cap=(200,260) if s=='langtang_2026' else (50,80); like=[];tol=None
    for t in (1,1.3,1.6,2.,2.5):
        da=abs((asp-st['aspect']+180)%360-180); m=ok&(abs(M['slope']-st['slope'])<=8*t)&(da<=45*t)&(abs(M['H']-st['H'])<=500*t)&(abs(M['ice']-st['ice'])<=.15*t)&(coh>.7); like=choose(m,cap,like); tol=t
        if len(like)>=target: break
    stab=choose(ok&(M['slope']<20)&(M['slope']>3)&(M['ice']==0),80,[]); steep=choose(ok&(M['ice']==0)&(abs(M['slope']-st['slope'])<=10),80,[]) if s=='chamoli_2021' else []
    o=dict(site=s,failure=FAIL[s],volume_m3=VOL[s],path=z['path'],row=z['row'],epsg=epsg,cx=cx,cy=cy,half=half,chip_step=step,outline_wkt=shapely.to_wkt(poly,2),centroid=[c.x,c.y],stats=st,season_centre_doy=cen,s2_tile_orbit=S2o,windows={k:[[dict(date=i['date'],id=i['item']['id'] if isinstance(i['item'],dict) else i['item'],cloud=round(i['cloud'],3),snow=round(i['snow'],3),fill=round(i['fill'],3)) for i in H] for H in v] for k,v in P.items()},like_tolerance=tol,like=like,stable=stab,steep_rock=steep)
    json.dump(o,open(p,'w')); return o
if __name__=='__main__':
    for s in (sys.argv[1:] or ['chamoli_2021','langtang_2026']+[k for k in GEOM if k not in('chamoli_2021','langtang_2026')]):
        t=time.time(); o=build(s); print(s,'doy',o['season_centre_doy'],{k:(len(v[0]),len(v[1]),(v[0]+v[1]) and min(i['date'] for i in v[0]+v[1]),(v[0]+v[1]) and max(i['date'] for i in v[0]+v[1])) for k,v in o['windows'].items()},'like',len(o['like']),'tol',o['like_tolerance'],'stable',len(o['stable']),'steep',len(o['steep_rock']),'s %.0f'%(time.time()-t),flush=True)
