"""s2: choose and fix cases, like slopes, decoys and eye-check draws.
Each case is joined ONLY to its own starting outline (about ten years before it, and about twenty). No end outline is opened here."""
import sys; sys.path.insert(0,'./work/icefoot/code')
from icelib import *; import subprocess
CAL=dict(slope=2.,z=400.,f=60.,ga=np.log(2.5),dE=np.log(1.35)); WID=[1,1.25,1.5,2,2.5,3,4]; NLIKE=50; NMIN=30
class Ctx:
    def __init__(s,reg,G,hts='cop'):
        s.reg=reg; s.g=grid(reg,G); s.S=np.load(W/f'S_{hts}_{reg}.npy'); s.cov=np.load(W/f'cov_{reg}.npy'); s.gr=G[G.region==reg].reset_index(drop=True); s.P={}; s.gr['r'],s.gr['c']=rc(s.g,s.gr.lon,s.gr.lat)
    def feet(s,t,y):
        """adds foot, zone and glacier size from the starting outline y"""
        a=outline(s.reg,s.g,y); fr,fc,fd,ur,uc,code=find_feet(s.S,a,s.cov,t.r.values.astype(np.int64),t.c.values.astype(np.int64),*D3); q=zone(a,a,s.cov,fr,fc,*DZ); t=t.copy(); t['fr'],t['fc'],t['fd'],t['ur'],t['uc'],t['code']=fr,fc,fd,ur,uc,code
        t['ice0']=q[:,2]; t['zcov']=q[:,4]; t.loc[(t.code==0)&~(t.zcov>=.8),'code']=2; ok=t.code==0; t['ga']=np.nan; t.loc[ok,'ga']=np.log(a[fr[ok],fc[ok]]); return t
    def pool(s,y):
        if y not in s.P: t=s.feet(s.gr,y); s.P[y]=t[t.code==0].reset_index().rename(columns={'index':'gi'})
        return s.P[y]
def choose(p,a,ev):
    """50 like slopes, 1-40 km away, same rock class, alike in slope, height, facing, glacier size and distance to the nearest earlier collapse; at least 300 m apart"""
    d=np.hypot(p.x-a['x'],p.y-a['y']); p=p[(d>=1000)&(d<=40000)&(p.rk==a['rk'])]
    if not len(p): return [],np.nan
    na=max(np.hypot(a['north'],a['east']),1e-6); ang=np.degrees(np.arccos(np.clip((p.north*a['north']+p.east*a['east'])/na/np.maximum(np.hypot(p.north,p.east),1e-6),-1,1)))
    Q=np.c_[(p.slope-a['slope'])/CAL['slope'],(p.z-a['z'])/CAL['z'],ang/CAL['f'],(p.ga-a['ga'])/CAL['ga'],np.log((near(p.x.values,p.y.values,*ev)+250)/(a['dE']+250))/CAL['dE']]; mx=np.abs(Q).max(1); ss=(Q**2).sum(1); best=[]
    X_,Y_=p.x.values,p.y.values
    for w in WID:
        i=np.where(mx<=w)[0]
        if len(i)<NLIKE and w<WID[-1]: continue
        got=[];X=[];Y=[]
        for j in i[np.argsort(ss[i],kind='stable')]:
            if X and (np.hypot(np.array(X)-X_[j],np.array(Y)-Y_[j])<300).any(): continue
            got.append(p.index[j]);X.append(X_[j]);Y.append(Y_[j])
            if len(got)==NLIKE: return got,w
        best=got
    return best,WID[-1]
def pga(M,Rr): return np.where(M<=6.5,np.exp(-.624+M-2.1*np.log(Rr+np.exp(1.29649+.25*M))),np.exp(-1.274+1.1*M-2.1*np.log(Rr+np.exp(-.48451+.524*M))))
def shake(EQ,lat,lon,t0,t1):
    e=EQ[(EQ.t>=t0)&(EQ.t<=t1+pd.Timedelta(days=1))]
    if not len(e): return 0.
    p=np.pi/180; h=6371*2*np.arcsin(np.sqrt(np.sin((e.latitude-lat)*p/2)**2+np.cos(lat*p)*np.cos(e.latitude*p)*np.sin((e.longitude-lon)*p/2)**2)); return float(pga(e.mag.values,np.hypot(h,e.depth.fillna(10)).values).max())
def earlier(E,e): k=E[(E['last']<=e['first'])&(E.id!=e['id'])]; return k.x.values,k.y.values
KEEP=['region','lon','lat','x','y','slope','z','north','east','rk','r','c','fr','fc','fd','ur','uc','ice0','zcov','ga','dE']
if __name__=='__main__':
    C,G=load_tables(); f=D/'eq_ak.csv'
    if not f.exists(): subprocess.run(['curl','-sf','-m','200','-o',str(f),'https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1995-01-01&endtime=2024-12-31&minmagnitude=5&minlatitude=55&maxlatitude=65&minlongitude=-156&maxlongitude=-130'],check=True)
    EQ=pd.read_csv(f); EQ['t']=pd.to_datetime(EQ.time).dt.tz_localize(None); print('earthquakes',len(EQ))
    X={r:Ctx(r,G) for r in REG}; C['reason']=''; L=[]; info={}
    for reg in REG:
        x=X[reg]; E=C[C.region==reg].sort_values(['first','last','id']).copy(); E['r'],E['c']=rc(x.g,E.lon,E.lat); kept=[]
        for i,e in E.iterrows():
            def out(s): C.loc[i,'reason']=s
            if e['first']<pd.Timestamp('1996-01-01'): out('before 1996'); continue
            y0=last_outline(e['first']); ya=start_outline(e['first']); C.loc[i,['y_last','y_start']]=[y0,ya]
            if y0 is None or y0-ya<6: out('missing: no pair of outlines six or more years apart'); continue
            t=x.feet(E.loc[[i]],ya).iloc[0]
            for k in ['r','c','fr','fc','fd','ur','uc','ice0','zcov','ga','code']: C.loc[i,k]=t[k]
            if t.code==2: out('missing: foot cannot be measured (outside the Alaska outlines or no heights)'); continue
            if t.code==1: out('foot did not touch glacier ice about ten years before'); continue
            if any(np.hypot(e.x-a,e.y-b)<1000 for a,b in kept): out('repeat within 1 km of an earlier kept case'); continue
            kept.append((e.x,e.y)); C.loc[i,'pga']=shake(EQ,e.lat,e.lon,e['first'],e['last']); ev=earlier(E,e); a=t.to_dict(); a['dE']=float(near(e.x,e.y,*ev)[0]); C.loc[i,'dE']=a['dE']
            y20=start_outline(e['first'],20); C.loc[i,'y_start20']=y20 if pd.Timestamp(e['first']).year>=2006 else np.nan
            p=x.pool(ya); l,w=choose(p,a,ev); C.loc[i,['n_like','widen']]=[len(l),w]
            out('too few like slopes' if len(l)<NMIN else 'earthquake, reported apart' if C.loc[i,'pga']>=.05 else 'used')
            q=p.loc[l].copy(); q['dE']=near(q.x.values,q.y.values,*ev); L.append(q[KEEP].assign(owner=e['id'],y_last=y0,y_start=ya,y_start20=C.loc[i,'y_start20']))
    C['strict']=C['first']>pd.Timestamp('2020-09-20'); L=pd.concat(L,ignore_index=True); U=C[C.reason=='used']
    # decoys: 200 like slopes run through exactly as if they were collapses
    pick=L[L.owner.isin(U.id)].drop_duplicates(['region','r','c']).sort_values(['region','r','c']).sample(200,random_state=SEED).reset_index(drop=True); dr=[]; DL=[]
    for j,e in pick.iterrows():
        par=C[C.id==e.owner].iloc[0]; E=C[C.region==e.region]; ev=earlier(E,par); a=e.to_dict(); p=X[e.region].pool(int(e.y_start)); l,w=choose(p,a,ev); dr.append(dict(a,id=f'D{j:03d}',parent=e.owner,n_like=len(l),widen=w)); q=p.loc[l].copy(); q['dE']=near(q.x.values,q.y.values,*ev); DL.append(q[KEEP].assign(owner=f'D{j:03d}',y_last=e.y_last,y_start=e.y_start,y_start20=e.y_start20))
    # eye check: 30 used cases and one like slope of each, shuffled under neutral numbers
    rng=np.random.default_rng([SEED,60]); ec=U.sort_values('id').iloc[rng.choice(len(U),30,replace=False)]; rows=[]
    for _,e in ec.iterrows():
        q=L[L.owner==e.id]; k=q.iloc[rng.integers(len(q))]; rows+=[dict(kind='collapse',owner=e.id,region=e.region,fr=int(e.fr),fc=int(e.fc),y_last=int(e.y_last),y_start=int(e.y_start),first=e['first']),dict(kind='like',owner=e.id,region=e.region,fr=int(k.fr),fc=int(k.fc),y_last=int(e.y_last),y_start=int(e.y_start),first=e['first'])]
    Y=pd.DataFrame(rows).iloc[rng.permutation(60)].reset_index(drop=True); Y.insert(0,'no',range(1,61))
    C.to_csv(FZ/'cases.csv',index=False); L.to_parquet(FZ/'like_slopes.parquet'); pd.DataFrame(dr).to_parquet(FZ/'decoys.parquet'); pd.concat(DL,ignore_index=True).to_parquet(FZ/'decoy_like_slopes.parquet'); Y.to_csv(FZ/'eye_key.csv',index=False)
    print(C.groupby(['reason','region']).size().unstack().fillna(0).astype(int).to_string()); print('strict among used',U.strict.sum() if 'strict' in U else C[C.reason=='used'].strict.sum())
    B=[]
    for _,e in U.iterrows():
        q=L[L.owner==e.id]; B.append(dict(slope=e.slope-q.slope.mean(),z=e.z-q.z.mean(),ga=e.ga-q.ga.mean(),fd=e.fd-q.fd.mean(),ice0=e.ice0-q.ice0.mean(),logdE=np.log(e.dE+250)-np.log(q.dE+250).mean(),facing=np.degrees(np.arccos(np.clip(q.north*e.north+q.east*e.east,-1,1))).mean()))
    B=pd.DataFrame(B); print('balance, case minus its like slopes'); print(B.describe().loc[['mean','50%','std']].round(3).to_string()); B.describe().to_csv(TB/'balance.csv'); print(U.widen.value_counts().to_string()); n=len(U)
    print('smallest shift of the average rank seen in 80 %% of tries: %.3f with %d cases'%(2.8*.2887/np.sqrt(n),n))
