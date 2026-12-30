"""Asia, Langtang Lirung and Chamar: same rules, one 100 km grid per case, pool from steep ground near ice. No landform measure."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from l2_freeze import *; import l1_prep
NEW=[dict(id='LANGTANG_LIRUNG_2026',lat=28.277,lon=85.519,year=2026,area_km2=.2),dict(id='CHAMAR_2026',lat=28.5336,lon=84.9345,year=2026,area_km2=.4)]
if __name__=='__main__':
    A=pd.read_csv(P+'cases.csv'); A=A[A.region=='HMA'][['id','lat','lon','year','area_km2']]; A=pd.concat([A,pd.DataFrame(NEW)],ignore_index=True); A['area']=A.area_km2.fillna(.1); A['reason']=''; A['cen']=-1; likes=[]; kept=[]
    A=A.sort_values(['year','id']).reset_index(drop=True)
    for i,e in A.iterrows():
        if e.year<2001: A.loc[i,'reason']='heights later than, or not surely before, the collapse'; continue
        f=W/f'{e.id}.npz'; g=Grid(round(e.lat,3),round(e.lon,3),-50040,50040,1112,1112); g.lat0,g.lon0=round(e.lat,3),round(e.lon,3)
        if not f.exists(): l1_prep.derive(srtm(g),g,['13','14','15'],f)
        if e.year==2026:   # shuttle gaps here: Copernicus (2011-2015) is also before these two collapses
            f=W/f'{e.id}.npz'; Z=cop(g,l1_prep.OK); print(e.id,'shuttle known within 500 m',known(load(e.id)[1],*[int(v) for v in g.rc(e.lon,e.lat)],D5,g.shape)); l1_prep.derive(Z,g,['13','14','15'],f)
        g,q=load(e.id); s,a,b=center(g,q,e.lon,e.lat,e.area); A.loc[i,['known500','knownpatch','cen']]=[a,b,s]
        if s<0 or a<.5 or b<.8: A.loc[i,'reason']='missing: gaps in the earlier heights'; continue
        new=e.year==2026
        if not new:
            if any(np.hypot((e.lon-x)*111320*np.cos(np.radians(e.lat)),(e.lat-y)*110900)<1000 for x,y in kept): A.loc[i,'reason']='repeat within 1 km of an earlier kept case'; continue
            kept.append((e.lon,e.lat))
        A.loc[i,'pga']=shake(e.lat,e.lon,pd.Timestamp(e.year,1,1),pd.Timestamp(e.year,12,31) if not new else pd.Timestamp(2026,1,2),'hma')
        v=one(g,q,s,0); ev=A[(A.year<e.year)]; er,ec=g.rc(ev.lon,ev.lat); ex=((ec+.5)*RES,-(er+.5)*RES); v['dE']=float(near([v['X']],[v['Y']],*ex)[0])
        for n in ('z','s','n','e','di','fr','dE','X','Y'): A.loc[i,'m_'+n]=v[n]
        yy,xx=np.mgrid[0:g.ny,0:g.nx]; m=(q['S']>=30)&(q['di']<=1000)&(np.hypot(yy-v['r'],xx-v['c'])*RES<=40000); w=np.flatnonzero(m); rng=np.random.default_rng([SEED,1000+i]); w=rng.choice(w,min(20000,len(w)),False); lo,la=g.lonlat(*np.unravel_index(w,g.shape))
        pl=pool(g,q,lo,la,np.zeros(len(w),int)); pl.insert(0,'region',e.id); L,wd=choose(g,q,pl,v,e.area,ex); A.loc[i,['n_like','widen']]=[len(L),wd]
        L2,_=choose(g,q,pl,v,e.area,None,False,np.random.default_rng([SEED,2000+i]))
        A.loc[i,'reason']='held out, reported last' if new else 'too few like slopes' if len(L)<30 else 'earthquake, reported apart' if A.loc[i,'pga']>=.05 else 'used (Asia, apart)'
        for z,l in ((1,L),(2,L2)): t=pl.loc[l].copy(); t['dE']=near(t.X,t.Y,*ex); likes.append(t.assign(owner=e.id,set=z,area=e.area))
        print(e.id,A.loc[i,'reason'],len(L),wd,'slope',round(v['s'],1),'height',round(v['z']),'known',round(a,2),round(b,2),flush=True)
    A.to_csv(F/'asia_frozen.csv',index=False); pd.concat(likes,ignore_index=True).to_parquet(F/'asia_like_slopes.parquet'); print(A.reason.value_counts())
