"""Choose cases, like slopes, decoys. Uses heights only for slope, height, facing and gaps."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from lib import *; import pandas as pd, json
P='./work/packet/'; W=D/'work'; F=pathlib.Path('./work/results/landform/frozen'); F.mkdir(exist_ok=True); SEED=20261224
RK={'rk_meta':1,'rk_plut':2,'rk_volc':3}
def rock(d): return sum(v*d[k].astype(int) for k,v in RK.items())
def load(r):
    q=dict(np.load(W/f'{r}.npz')); a=q['grid']; g=Grid(a[0],a[1],a[2],a[3],int(a[4]),int(a[5])); q['mis']=np.isnan(q['Z']); return g,q
D5=disk(500)
def known(q,r,c,d,shape):
    rr=r+d[0]; cc=c+d[1]; k=(rr>=0)&(cc>=0)&(rr<shape[0])&(cc<shape[1]); return 1-q['mis'][rr[k],cc[k]].sum()/len(rr)-(~k).sum()/len(rr)
def pool(g,q,lon,lat,rk):
    """cells -> their patch centres, once each, with the matching variables"""
    r,c=g.rc(lon,lat); k500=ndi.convolve((~q['mis']).astype('f4'),FT,mode='constant')[r,c]
    sn=q['sn'][r,c]; ok=(sn>=0)&(k500>=.5); d=pd.DataFrame(dict(cen=sn[ok],rk=np.asarray(rk)[ok])).drop_duplicates('cen').reset_index(drop=True)
    return feats(g,q,d)
FT=np.zeros((13,13),'f4'); FT[D5[0]+6,D5[1]+6]=1/len(D5[0])
def feats(g,q,d):
    i=d.cen.values; d['r'],d['c']=np.unravel_index(i,q['Z'].shape)
    for n,k in dict(z='Z',s='S',n='N',e='E',di='di',fr='fr').items(): d[n]=q[k].ravel()[i]
    d['X']=(d.c+.5)*RES; d['Y']=-(d.r+.5)*RES; return d.dropna(subset=['z','s']).reset_index(drop=True)
def near(x,y,ex,ey): return np.full(len(x),1e6) if len(ex)==0 else np.sqrt(((np.asarray(x)[:,None]-ex)**2+(np.asarray(y)[:,None]-ey)**2).min(1))
CAL=dict(s=2,z=400,f=60,fr=.3,di=np.log(3),dE=np.log(1.35)); WID=[1,1.25,1.5,2,2.5,3,4]
def choose(g,q,pl,a,area,ev,full=True,rng=None,rockmatch=True):
    """a: dict of the case's own values. Returns pool rows of the like slopes and the widening used."""
    d=np.hypot(pl.X-a['X'],pl.Y-a['Y']); m=(d>=1000)&(d<=40000)
    if rockmatch: m&=pl.rk==a['rk']
    p=pl[m]
    if full:
        ang=np.degrees(np.arccos(np.clip(p.n*a['n']+p.e*a['e'],-1,1)))
        Q=np.c_[(p.s-a['s'])/CAL['s'],(p.z-a['z'])/CAL['z'],ang/CAL['f'],(p.fr-a['fr'])/CAL['fr'],np.log((p.di+90)/(a['di']+90))/CAL['di'],np.log((near(p.X,p.Y,*ev)+250)/(a['dE']+250))/CAL['dE']]
    else: Q=np.c_[(p.fr-a['fr'])/.1,np.log((p.di+90)/(a['di']+90))/np.log(1.5)]
    mx=np.abs(Q).max(1); ss=(Q**2).sum(1); pd_=disk(math.sqrt(area*1e6/math.pi)); best=[]
    for w in WID:
        i=np.where(mx<=w)[0]
        if len(i)<50 and w<WID[-1]: continue
        i=i[np.argsort(ss[i],kind='stable')] if full else rng.permutation(i)
        got=[]; X=[];Y=[]
        for j in i:
            row=p.iloc[j]
            if X and (np.hypot(np.array(X)-row.X,np.array(Y)-row.Y)<300).any(): continue
            if known(q,int(row.r),int(row.c),pd_,q['Z'].shape)<.8: continue
            got.append(p.index[j]); X.append(row.X); Y.append(row.Y)
            if len(got)==50: return got,w
        best=got
    return best,WID[-1]
def pga(M,R): return np.where(M<=6.5,np.exp(-.624+M-2.1*np.log(R+np.exp(1.29649+.25*M))),np.exp(-1.274+1.1*M-2.1*np.log(R+np.exp(-.48451+.524*M))))
EQ={k:pd.read_csv(D/f'eq_{k}.csv').assign(t=lambda d:pd.to_datetime(d.time).dt.tz_localize(None)) for k in ('ak','hma')}
def shake(lat,lon,t0,t1,k):
    e=EQ[k]; e=e[(e.t>=t0)&(e.t<=t1+pd.Timedelta(days=1))]
    if not len(e): return 0.
    p=np.pi/180; h=6371*2*np.arcsin(np.sqrt(np.sin((e.latitude-lat)*p/2)**2+np.cos(lat*p)*np.cos(e.latitude*p)*np.sin((e.longitude-lon)*p/2)**2)); return float(pga(e.mag.values,np.hypot(h,e.depth.fillna(10)).values).max())
def center(g,q,lon,lat,area):
    r,c=g.rc(lon,lat); r,c=int(r),int(c); s=int(q['sn'][r,c]) if 0<=r<g.ny and 0<=c<g.nx else -1; a=known(q,r,c,D5,q['Z'].shape)
    if s<0: return s,a,0.
    i,j=divmod(s,g.nx); return s,a,known(q,i,j,disk(math.sqrt(area*1e6/math.pi)),q['Z'].shape)
def one(g,q,cen,rk):
    d=feats(g,q,pd.DataFrame(dict(cen=[cen],rk=[rk]))).iloc[0]; return d.to_dict()
if __name__=='__main__':
    C=pd.read_csv(P+'cases.csv',parse_dates=['first','last']); G=pd.read_parquet(P+'ground.parquet'); C['area']=C.area_km2.fillna(.1); C['rk']=rock(C)
    C['reason']=''; C['known500']=np.nan; C['knownpatch']=np.nan; C['pga']=np.nan; C['cen']=-1; likes=[]; pools={}; ctx={}
    lk_id=0
    for reg in ['STE','GLBA','CHU']:
        g,q=load(reg); k=G[G.region==reg]; pl=pool(g,q,k.lon.values,k.lat.values,rock(k).values); pl.insert(0,'region',reg); pools[reg]=pl; ctx[reg]=(g,q)
        E=C[C.region==reg].sort_values(['first','last','id']); er,ec=g.rc(E.lon,E.lat); E=E.assign(X=(ec+.5)*RES,Y=-(er+.5)*RES); kept=[]
        t0=pd.Timestamp('2000-02-23' if reg=='GLBA' else '2015-01-17')
        for i,e in E.iterrows():
            if e['first']<t0: C.loc[i,'reason']='heights later than, or not surely before, the collapse'; continue
            s,a,b=center(g,q,e.lon,e.lat,e.area); C.loc[i,['known500','knownpatch','cen']]=[a,b,s]
            if s<0 or a<.5 or b<.8: C.loc[i,'reason']='missing: gaps in the earlier heights'; continue
            if any(np.hypot(e.X-x,e.Y-y)<1000 for x,y in kept): C.loc[i,'reason']='repeat within 1 km of an earlier kept case'; continue
            kept.append((e.X,e.Y)); C.loc[i,'pga']=shake(e.lat,e.lon,e['first'],e['last'],'ak')
            v=one(g,q,s,e.rk); ev=E[E['last']<=e['first']]; ev=ev[ev.index!=i]; ex=(ev.X.values,ev.Y.values); v['dE']=float(near([v['X']],[v['Y']],*ex)[0])
            for n in ('z','s','n','e','di','fr','dE','X','Y'): C.loc[i,'m_'+n]=v[n]
            L,w=choose(g,q,pl,v,e.area,ex); C.loc[i,'n_like']=len(L); C.loc[i,'widen']=w
            L2,w2=choose(g,q,pl,v,e.area,None,False,np.random.default_rng([SEED,i])); C.loc[i,'n_like2']=len(L2)
            C.loc[i,'reason']='too few like slopes' if len(L)<30 else ('earthquake, reported apart' if C.loc[i,'pga']>=.05 else 'used')
            for z,l in ((1,L),(2,L2)):
                t=pl.loc[l].copy(); t['dE']=near(t.X,t.Y,*ex); likes.append(t.assign(owner=e.id,set=z,area=e.area))
    L=pd.concat(likes,ignore_index=True)
    used=C[C.reason=='used']; o=L[(L.set==1)&L.owner.isin(used.id)].drop_duplicates(['region','cen']).sort_values(['region','cen'])
    dc=o.sample(200,random_state=SEED).reset_index(drop=True); dl=[]; rows=[]
    for j,e in dc.iterrows():
        g,q=ctx[e.region]; par=C[C.id==e.owner].iloc[0]; E=C[C.region==e.region]; er,ec=g.rc(E.lon,E.lat); E=E.assign(X=(ec+.5)*RES,Y=-(er+.5)*RES); ev=E[E['last']<=par['first']]; ev=ev[ev.id!=par.id]; ex=(ev.X.values,ev.Y.values)
        v=e.to_dict(); l,w=choose(g,q,pools[e.region],v,e.area,ex); rows.append(dict(v,id=f'D{j:03d}',parent=e.owner,first=par['first'],n_like=len(l),widen=w)); t=pools[e.region].loc[l].copy(); t['dE']=near(t.X,t.Y,*ex); dl.append(t.assign(owner=f'D{j:03d}',set=1,area=e.area))
    C.to_csv(F/'cases_frozen.csv',index=False); L.to_parquet(F/'like_slopes.parquet'); pd.DataFrame(rows).to_csv(F/'decoys.csv',index=False); pd.concat(dl,ignore_index=True).to_parquet(F/'decoy_like_slopes.parquet')
    for r,p in pools.items(): p.to_parquet(W/f'pool_{r}.parquet')
    json.dump({'split':[['GLBA','CHU','STE'],['STE','CHU','GLBA'],['STE','GLBA','CHU']],'meaning':'train, train, judge','seed':SEED},open(F/'split.json','w'))
    print(C[C.region!='HMA'].groupby(['region','reason']).size().to_string()); print({r:len(p) for r,p in pools.items()})
    print('widening',used.widen.value_counts().to_dict(),'n like',used.n_like.describe().to_dict())
