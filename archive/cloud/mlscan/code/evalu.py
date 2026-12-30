"""Training rows, leave-one-region-out trees, equal-false-find scoring, bootstrap."""
import os,sys,pickle,numpy as np,pandas as pd,lightgbm as lgb; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mlcore as m
FE=os.environ.get('FEAT','')
def ld(tag): z=np.load(f'{FE}/{tag}.npz'); return z['X'],[str(a) for a in z['names']],{k[2:]:z[k] for k in z.files if k.startswith('S_')},pickle.load(open(f'{FE}/{tag}.pkl','rb'))
def geo(n): return pickle.load(open(f'{FE}/{n}_geo.pkl','rb'))
SEASON={'warm':'x'}
def rows(n,seeds=range(5),neg=9000):
    """Training pixels of one region: every planted pixel (label 1), random + uphill-decoy + high-stack pixels (label 0)."""
    g=geo(n); X=[];y=[];rng=np.random.default_rng(3); w=[]
    for s in seeds:
        A,nm,S,P=ld(f'{n}_tr{s}'); L=np.zeros((400,400),bool); U=L.copy(); E=L.copy()
        for p in P: (L if p['rate']>0 else U)[p['Y'],p['X']]|=p['p']>.5; E[p['Y'],p['X']]|=p['p']>.02
        pos=np.flatnonzero((L&~U&g['ok']).ravel()); free=(g['ok']&~E).ravel(); f=np.flatnonzero(free); hard=f[np.argsort(-A[nm.index('t_S_g1')].ravel()[f])[:6000]]
        up=np.flatnonzero((U&~L&g['ok']).ravel()); ng=np.unique(np.r_[rng.choice(f,neg,False),rng.choice(hard,3000,False),up]); i=np.r_[pos,ng]
        wt=np.r_[np.ones(len(pos)),np.where(np.isin(ng,hard)|np.isin(ng,up),1.,len(f)/neg/4)]; X.append(A.reshape(len(nm),-1)[:,i].T); y.append(np.r_[np.ones(len(pos)),np.zeros(len(ng))]); w.append(wt)
    return np.concatenate(X),np.concatenate(y),np.concatenate(w),nm
def fit(regs,cols,cache,reg=5.,rounds=400):
    X=np.concatenate([cache[r][0] for r in regs]); y=np.concatenate([cache[r][1] for r in regs]); w=np.concatenate([cache[r][2]*1e5/cache[r][2].sum() for r in regs]); ix=[cache[regs[0]][3].index(c) for c in cols]
    return lgb.train(dict(objective='binary',num_leaves=31,learning_rate=.05,feature_fraction=.6,bagging_fraction=.7,bagging_freq=1,min_data_in_leaf=200,lambda_l2=reg,verbose=-1,num_threads=2,seed=1),lgb.Dataset(X[:,ix],y,weight=w,feature_name=list(cols)),rounds)
def pmap(b,A,nm,ok):
    ix=[nm.index(c) for c in b.feature_name()]; o=np.full(400*400,-9e9,'f4'); q=np.flatnonzero(ok.ravel()); o[q]=b.predict(A.reshape(len(nm),-1)[ix][:,q].T,num_threads=2); return o.reshape(400,400)
def feet(P): return [((p['Y'],p['X']),p['p']>.5) for p in P]
def evaluate(n,score,seeds,movers,rates=(1.,),smooth=0,key=None):
    """score(tag,A,nm,S) -> map. Returns per-plant rows, mover rows, thresholds. Threshold from the sign-reversed unplanted stack of the same region."""
    g=geo(n); A,nm,S,_=ld(f'{n}_rev0'); r0=m.smooth_score(score(A,nm,S,g),smooth); th={r:m.thr_for(r0,g['ok'],g['km2'],r) for r in rates}; out=[]; mv=[]
    for s in seeds:
        A,nm,S,P=ld(f'{n}_te{s}'); a=m.smooth_score(score(A,nm,S,g),smooth)
        for r in rates:
            h,_=m.hits(a,g['ok'],th[r],feet(P)); out+=[dict(region=n,seed=s,ff=r,hit=int(b),rate=p['rate'],area=p['area'],kind=p['kind'],y=p['y'],x=p['x'],sens=float(g['sens'][p['y'],p['x']]),bad=bool(g['bad'][p['y'],p['x']]),coh=float(g['coh'][p['Y'],p['X']][p['p']>.5].mean()),tree=float(g['tree'][p['y'],p['x']])) for p,b in zip(P,h)]
    if movers:
        A,nm,S,_=ld(f'{n}_real'); a=m.smooth_score(score(A,nm,S,g),smooth)
        for r in rates:
            h,k=m.hits(a,g['ok'],th[r],movers); h0,k0=m.hits(r0,g['ok'],th[r],movers); mv+=[dict(region=n,ff=r,id=i,hit=int(b),chance=int(c),px=int(f[1].sum()),y=(f[0][0].start+f[0][0].stop)//2,x=(f[0][1].start+f[0][1].stop)//2,finds=k,falses=k0) for i,(b,c,f) in enumerate(zip(h,h0,movers))]
    return pd.DataFrame(out),pd.DataFrame(mv),th
def boot(a,b,B=5000,seed=0,col='hit'):
    """Interval of mean(a)-mean(b), mean over regions of region recall; draws regions, then 0.1-degree blocks inside. a,b aligned rows."""
    d=pd.DataFrame(dict(region=a.region.values,d=a[col].values.astype(float)-b[col].values,bk=(a.y.values//100)*4+a.x.values//100)); T={r:q.groupby('bk').d.agg(['sum','count']).values for r,q in d.groupby('region')}; R=list(T); rng=np.random.default_rng(seed); o=[]
    for _ in range(B):
        v=[]
        for r in rng.choice(len(R),len(R)): t=T[R[r]]; q=t[rng.integers(0,len(t),len(t))].sum(0); v.append(q[0]/q[1])
        o.append(np.mean(v))
    pr=d.groupby('region').d.mean(); return float(pr.mean()),np.percentile(o,[2.5,97.5]),pr
