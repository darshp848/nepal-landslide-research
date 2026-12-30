"""s3: read the frozen lists and measure the feet in the outlines before each date. Run only after the freeze.
With FAKE in the command line the end outlines are replaced by the starting outline with random holes, to try the code without seeing a result."""
import sys; sys.path.insert(0,'./work/icefoot/code')
from s2_freeze import *
FAKE='FAKE' in sys.argv; OUT=W/('fake' if FAKE else 'out'); OUT.mkdir(exist_ok=True)
_c={}
def ol(reg,g,y,kind='overall',end=False):
    k=(reg,y,kind,end and FAKE)
    if k not in _c:
        if len(_c)>60: _c.pop(next(iter(_c)))
        a=outline(reg,g,y if not (end and FAKE) else 1986,kind)
        if end and FAKE:
            rng=np.random.default_rng([y,len(reg)]); n=ndi.gaussian_filter(rng.standard_normal(a.shape).astype('f4'),6); a=np.where(n>np.quantile(n[::7,::7],.8),0,a)
        _c[k]=a
    return _c[k]
def lost(X,t,a,b,endb=True):
    """for each row the zone shares between outline years a and b (column names or arrays)"""
    o=np.full((len(t),6),np.nan); A=np.asarray(a,float); B=np.asarray(b,float); rg=t.region.values
    for reg in REG:
        x=X[reg]; m0=(rg==reg)&np.isfinite(A)&np.isfinite(B)&(A>=1986)&(B<=2020)&(t.fr.values>=0)
        for p,q in sorted(set(zip(A[m0],B[m0]))):
            m=np.flatnonzero(m0&(A==p)&(B==q)); o[m]=zone(ol(reg,x.g,int(p)),ol(reg,x.g,int(q),end=endb),x.cov,t.fr.values[m].astype(np.int64),t.fc.values[m].astype(np.int64),*DZ)
    return o
def below(X,t,b):
    o=np.full(len(t),np.nan)
    for reg in REG:
        x=X[reg]; r_=(t.region.values==reg)&(t.fr.values>=0)
        for q in np.unique(np.asarray(b)[r_]):
            m=np.flatnonzero(r_&(np.asarray(b)==q)); o[m]=icebelow(x.S,ol(reg,x.g,int(q),end=True),x.cov,t.fr.values[m].astype(np.int64),t.fc.values[m].astype(np.int64),t.ur.values[m],t.uc.values[m],*DS[:2])
    return o
def measure(X,t):
    t=t.reset_index(drop=True).copy(); t[['fr','fc']]=t[['fr','fc']].fillna(-1).astype(np.int64); ya,yb=t.y_start.values.astype(float),t.y_last.values.astype(float); o=lost(X,t,ya,yb)
    t['loss'],t['gain'],t['ice_a'],t['ice_b'],t['zc'],t['passed']=o.T; t['net']=t.loss-t.gain; t['loss_of_ice']=t.loss/t.ice_a; t['below']=below(X,t,yb)
    t['loss_back2']=lost(X,t,ya,yb-2)[:,0]; t['loss20']=lost(X,t,t.y_start20.values,yb)[:,0]
    # the slope against itself: equal windows of the same slope that start earlier
    n=yb-ya; S=[]
    for s in range(1986,2014,2):
        a=np.where(s<=ya-2,s,np.nan); S.append(lost(X,t,a,a+n)[:,0])
    S=np.array(S); k=np.isfinite(S).sum(0)
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); t['self']=np.where(k>=2,t.loss-np.nanmean(S,0),np.nan)
    t['n_self']=k; return t
def profile(X,t):
    """ice and rubble-on-ice share of the zone in outlines around the date. Diagnostic only: it uses outlines after the collapse and enters no test."""
    t=t.reset_index(drop=True); P={}
    for d in range(-6,7,2):
        y=t.y_last.values.astype(float)+d; o=lost(X,t,np.where((y>=1986)&(y<=2020),y,np.nan),np.where((y>=1986)&(y<=2020),y,np.nan),endb=False); P[f'ice{d:+d}']=o[:,2]
        z=np.full(len(t),np.nan)
        for reg in REG:
            for q in range(1986,2021,2):
                m=np.flatnonzero((t.region.values==reg)&(y==q)&(t.fr.values>=0))
                if len(m): a=ol(reg,X[reg].g,q,'debris'); z[m]=zone(a,a,X[reg].cov,t.fr.values[m].astype(np.int64),t.fc.values[m].astype(np.int64),*DZ)[:,2]
        P[f'deb{d:+d}']=z
    return pd.concat([t[['region','owner' if 'owner' in t else 'id']],pd.DataFrame(P)],axis=1)
if __name__=='__main__':
    C,G=load_tables(); C=pd.read_csv(FZ/'cases.csv',parse_dates=['first','last']); L=pd.read_parquet(FZ/'like_slopes.parquet'); X={r:Ctx(r,G) for r in REG}
    U=C[C.reason.isin(['used','earthquake, reported apart'])]
    measure(X,U).to_parquet(OUT/'cases.parquet'); measure(X,L).to_parquet(OUT/'likes.parquet')
    dc=pd.read_parquet(FZ/'decoys.parquet'); measure(X,dc.drop(columns=['owner'])).to_parquet(OUT/'decoys.parquet'); measure(X,pd.read_parquet(FZ/'decoy_like_slopes.parquet')).to_parquet(OUT/'decoy_likes.parquet'); print('cases, like slopes, decoys measured',flush=True)
    # heights surely older than the event: feet found again on the shuttle map (south of 60 degrees) for events before 2015; Copernicus already serves 2015 on
    XS={r:Ctx(r,G,'srtm') for r in ('STE','GLBA')}; oc=[];ol_=[]
    u=U[(U['first']>=pd.Timestamp('2000-02-23'))&(U['first']<pd.Timestamp('2015-02-01'))&(U.lat<60)&(U.reason=='used')]
    for reg in XS:
        for ya in sorted(u[u.region==reg].y_start.unique()):
            own=u[(u.region==reg)&(u.y_start==ya)]; oc.append(XS[reg].feet(own,int(ya))); q=L[L.owner.isin(own.id)&(L.lat<60)]; ol_.append(XS[reg].feet(q,int(ya)))
    XX=dict(X,**XS)
    for t,n in ((oc,'cases_srtm'),(ol_,'likes_srtm')): t=pd.concat(t); t=t[t.code==0]; measure(XX,t).to_parquet(OUT/f'{n}.parquet')
    # all ice-touching steep ground for test B, for the pair of outlines of every used case
    P=[]
    for (reg,ya,yb),_ in U.groupby(['region','y_start','y_last']):
        p=X[reg].pool(int(ya)); t=p[['region','gi','x','y','fr','fc','ur','uc']].copy(); t['y_start'],t['y_last']=ya,yb; o=lost(X,t,t.y_start.values,t.y_last.values); t['loss']=o[:,0]; t['gain']=o[:,1]; t['below']=below(X,t,t.y_last.values); P.append(t.drop(columns=['ur','uc','fr','fc']))
    pd.concat(P,ignore_index=True).to_parquet(OUT/'ground.parquet'); print('ground measured',flush=True)
    if not FAKE: profile(X,U).to_parquet(OUT/'profile_cases.parquet'); profile(X,L).to_parquet(OUT/'profile_likes.parquet')
