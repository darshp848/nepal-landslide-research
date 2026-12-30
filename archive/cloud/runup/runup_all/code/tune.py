import sys, itertools, pickle, os, numpy as np, pandas as pd
sys.path.insert(0,'./work/runup/code'); import lib as L
from multiprocessing import Pool
FS=L.FS; HR=L.HR
TONS=(4,6,10); QS=(3,5,10)
def plant(y,bad,e,q,seed,n=24,step=15):
    """plants in place: y with n planted run-ups, and their end samples"""
    rng=np.random.default_rng(seed); W=12*FS; ends=[]
    good=np.where((e['r']>30)&(e['a']<np.quantile(e['a'],.99)))[0]
    tap=np.ones(W); k=FS//2; tap[:k]=np.linspace(0,1,k); tap[-2*FS:]=np.linspace(1,0,2*FS)
    for j in range(n):
        tf=int((10+step*j+rng.random()*3)*24*HR)
        if tf>=len(y) or bad[tf-24*HR:tf].mean()>.1: continue
        for _ in range(50):
            c=e['i'][rng.choice(good)]-FS
            if c>0 and c+W<len(y) and not bad[c:c+W].any(): break
        w=y[c:c+W]*tap; w=w/np.abs(w).max()
        u=rng.random(100); left=0.5*((12.5/0.5)**u)-0.5   # hours left, density ~ 1/(left+0.5)
        for h in left:
            s=int(tf-h*HR); 
            if s+W>=len(y) or bad[s:s+W].any(): continue
            rms=np.median(np.abs(y[max(0,s-600*FS):s:7]))*1.48
            y[s:s+W]+=(w*q*rms*np.exp(.3*rng.standard_normal())).astype(np.float32)
        ends.append(tf)
    return y,ends
SIM=[(t,c,N,K,D,f) for t in TONS for c in range(4) for N in (3,5,8,12) for K in (3,4) for D,f in ((0,1),(3,1),(7,1),(7,1.5))]
CNT=[(t,N,K,D,f) for t in TONS for N in (5,10,20,40) for K in (3,4) for D,f in ((0,1),(3,1),(7,1),(7,1.5))]
SHK=[(X,K,D) for X in (1.25,1.5,2,3,5) for K in (3,4) for D in (0,3,7)]
def al_sim(E,p): t,c,N,K,D,f=p; e=E[t]; return L.dedupe(L.rule(e['i']+200,e['nm'][:,c],N,K,D,f,key=('s',t,c)))
def al_cnt(E,p):
    t,N,K,D,f=p; e=E[t]
    return L.dedupe(L.rule(e['i']+200,e.setdefault('pc',L.plaincounts(e)) if 'pc' not in e else e['pc'],N,K,D,f,key=('c',t)))
def al_shk(m,p): return L.shkalerts(m,*p)
def one(a):
    name,s,b,q=a; x,t0=L.load(name,s,b); y,bad=L.filt(x); del x
    ends=[]; L._TM.clear()
    if q: y,ends=plant(y,bad,L.detect(y,bad,10),q,seed=int(q*1000)+sum(map(ord,name)))
    E={t:L.detect(y,bad,t) for t in TONS}; m=L.shaking(y,bad); print(name,q,{t:len(E[t]['i']) for t in E},flush=True); yrs=(~bad).sum()/FS/86400/365.25
    g=lambda al:(len(al),sum(L.success(al,tf) for tf in ends))
    return name,q,yrs,len(ends),[g(al_sim(E,p)) for p in SIM],[g(al_cnt(E,p)) for p in CNT],[g(al_shk(m,p)) for p in SHK]
if __name__=='__main__':
    ST=eval(sys.argv[1])
    with Pool(2) as po: R=po.map(one,[(n,a,b,q) for n,a,b in ST for q in (0,)+QS],chunksize=1)
    pickle.dump(R,open('./work/runup/tune.pkl','wb'))
    for kind,G,ix in (('similar',SIM,4),('counts',CNT,5),('shaking',SHK,6)):
        ns=[s[0] for s in ST]; rate=np.array([[r[ix][i][0]/r[2] for i in range(len(G))] for r in R if r[1]==0]); 
        sen=np.array([[[r[ix][i][1]/r[3] for i in range(len(G))] for r in R if r[0]==n and r[1]] for n in ns]) # st,q,grid
        T=pd.DataFrame(dict(p=G,mean_rate=rate.mean(0),max_rate=rate.max(0),sens=sen.mean((0,1)),**{f'q{q}':sen.mean(0)[k] for k,q in enumerate(QS)},**{'rate_'+n:rate[k] for k,n in enumerate(ns)}))
        T.to_csv(f'./work/results/tuning_{kind}.csv',index=False)
        ok=T[(T.mean_rate<=8)&(T.max_rate<=12)].sort_values(['sens','mean_rate'],ascending=[False,True])
        print(kind,'eligible',len(ok),'of',len(T)); print(ok.head(6).round(2).to_string()); print('best ignoring limits'); print(T.sort_values('sens',ascending=False).head(3).round(2).to_string(),flush=True)
