"""Shared processing: load pairs, correct, loop-check, stack with epoch bootstrap, small-baseline inversion, local anomaly."""
import os,json,pickle,datetime as dt,itertools
import numpy as np
from scipy.ndimage import gaussian_filter
from concurrent.futures import ThreadPoolExecutor
LAM=5.546576; K=-LAM/(4*np.pi)          # cm per rad; + = towards the satellite (LiCSAR convention as used by LiCSBAS)
H,W=360,410; PX_E,PX_N=98.0,110.8        # pixel size in metres at 28.3 N
TP=2*np.pi
D=lambda e: dt.datetime.strptime(e,'%Y%m%d')
yr=lambda e:(D(e)-dt.datetime(2015,1,1)).days/365.25
def load(CA,f,pairs):
    def one(p):
        z=np.load(f'{CA}/ifg/{f}/{p}.npz'); return z['unw'],z['cc']
    with ThreadPoolExecutor(2) as ex: r=list(ex.map(one,pairs))
    u=np.stack([a for a,_ in r]); c=np.stack([b for _,b in r]); return u,c
def gf(a,s): return gaussian_filter(a.astype('f4'),(s*1000/PX_N,s*1000/PX_E),mode='constant',truncate=3)
def local_fit(v,ok,h,s_out=1.5,s_in=0.0):
    """Moving-window (Gaussian, sigma s_out km) regression v ~ a + b*h over ok pixels; returns prediction everywhere."""
    w=ok.astype('f4'); v0=np.where(ok,v,0).astype('f4'); h0=(h-4000)/1000
    S=[gf(x,s_out) for x in (w,w*h0,w*h0*h0,v0,v0*h0)]
    den=S[0]*S[2]-S[1]**2
    with np.errstate(all='ignore'):
        b=(S[0]*S[4]-S[1]*S[3])/(den+0.01*S[0]**2)     # ridge: slope shrinks to 0 where relief is small
        a=(S[3]-b*S[1])/S[0]; o=a+b*h0
    o[S[0]<0.02]=np.nan; return o
def height_correct(u,ok,fit,h,X,Y):
    """Per ifg: robust fit of 1,x,y,h,h^2 over reference pixels; two re-weighted passes. Returns corrected phase, R2-like reduction."""
    h0=(h-3500)/1000; A=np.stack([np.ones_like(h0),X,Y,h0,h0**2],-1).reshape(-1,5)
    sd0=np.full(len(u),np.nan);sd1=sd0.copy()
    for i in range(len(u)):
        m=(ok[i]&fit).ravel(); y=u[i].ravel()
        if m.sum()<500: u[i]=np.nan; continue
        idx=np.flatnonzero(m); y_=y[idx]; w=np.ones(len(idx)); sd0[i]=1.4826*np.median(abs(y_-np.median(y_)))
        for _ in range(4):
            Aw=A[idx]*w[:,None]; c=np.linalg.solve(Aw.T@A[idx]+1e-6*np.eye(5),Aw.T@y_); r=y_-A[idx]@c
            s=1.4826*np.median(abs(r-np.median(r)))+1e-3; w=1/(1+(r/(2*s))**2)
        sd1[i]=s; u[i]-=(A@c).reshape(H,W).astype('f4')
    return u,sd0,sd1
def loops(pairs):
    ix={p:i for i,p in enumerate(pairs)}; ad={}
    for p in pairs: ad.setdefault(p[:8],[]).append(p[9:])
    return np.array([(ix[f'{a}_{b}'],ix[f'{b}_{c}'],ix[f'{a}_{c}']) for a in ad for b in ad[a] for c in ad.get(b,[]) if f'{a}_{c}' in ix])
def loop_mask(u,ok,L,n_iter=2):
    """Null ifg-pixels whose loops are mostly broken (|closure|>pi/2 after removing the loop's median). Returns ok, bad-loop fraction."""
    first=None
    for it in range(n_iter):
        nb=np.zeros(u.shape,'u1'); na=np.zeros(u.shape,'u1'); B=np.zeros((H,W),'f4');T=B.copy(); C=B.copy()
        for a,b,c in L:
            m=ok[a]&ok[b]&ok[c]
            if m.sum()<200: continue
            q=u[a]+u[b]-u[c]; q=q-np.median(q[m]); bad=m&(abs(q)>np.pi/2); B+=bad;T+=m; C+=np.where(m&~bad,q,0)
            for k in (a,b,c): nb[k]+=bad; na[k]+=m
        if first is None: first=np.where(T>0,B/np.maximum(T,1),np.nan)
        kill=(na>0)&(nb>0.5*na); ok=ok&~kill
        if it==0: print('   loop pass',it,'loops',len(L),'mean bad fraction',np.nansum(B)/max(T.sum(),1),'ifg-pixels nulled',kill.sum()/max(ok.sum()+kill.sum(),1),flush=True)
    return ok,first,C/np.maximum(T-B,1)
def stack(u,ok,cc,pairs,nboot=200,seed=0,block=None):
    """Velocity cm/yr (LOS, + towards satellite) = sum(w phi dt)/sum(w dt^2). Epoch bootstrap: each draw reweights acquisitions."""
    P=np.flatnonzero(ok.any(0).ravel()); dtv=np.array([yr(p[9:])-yr(p[:8]) for p in pairs],'f4')
    eps=sorted({e for p in pairs for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}
    I=np.array([[ie[p[:8]],ie[p[9:]]] for p in pairs])
    rng=np.random.default_rng(seed); M=[np.ones(len(pairs),'f4')]
    for _ in range(nboot):
        m=np.bincount(rng.integers(0,len(eps),len(eps)),minlength=len(eps)).astype('f4'); M.append(m[I[:,0]]*m[I[:,1]])
    M=np.stack(M)                                     # (nboot+1, n_ifg)
    v=np.full(H*W,np.nan,'f4'); s=v.copy(); n=np.zeros(H*W,'i4')
    uf=u.reshape(len(pairs),-1); kf=ok.reshape(len(pairs),-1); cf=cc.reshape(len(pairs),-1)
    for k in range(0,len(P),20000):
        q=P[k:k+20000]; w=np.where(kf[:,q],(cf[:,q]/255.)**2,0).astype('f4'); y=np.where(kf[:,q],uf[:,q],0)
        num=(M*dtv)@(w*y); den=(M*dtv**2)@w
        with np.errstate(all='ignore'): R=K*num/den
        v[q]=R[0]; s[q]=1.4826*np.nanmedian(abs(R[1:]-np.nanmedian(R[1:],0)),0) if nboot else np.nan; n[q]=kf[:,q].sum(0)
    return v.reshape(H,W),s.reshape(H,W),n.reshape(H,W)
def sbas(u,ok,cc,pairs,pix,gamma=0.02):
    """Weighted small-baseline inversion with a weak linear-motion tie (NSBAS) across network gaps. Returns t, displacement (cm), n components."""
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse import coo_matrix
    eps=sorted({e for p in pairs for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}; ne=len(eps); t=np.array([yr(e) for e in eps])
    I=np.array([[ie[p[:8]],ie[p[9:]]] for p in pairs]); r,c=pix
    Y=u[:,r,c]*K; Wt=np.where(ok[:,r,c],(cc[:,r,c]/255.)**2,0)
    out=np.full((len(r),ne),np.nan); nc=np.zeros(len(r),int); vel=np.full(len(r),np.nan); used=np.zeros(len(r),int)
    for k in range(len(r)):
        w=Wt[:,k]; g=np.flatnonzero(w>0)
        if len(g)<20: continue
        A=np.zeros((ne+2,ne+2)); b=np.zeros(ne+2); i,j=I[g].T; wg=w[g]; y=Y[g,k]
        np.add.at(A,(i,i),wg);np.add.at(A,(j,j),wg);np.add.at(A,(i,j),-wg);np.add.at(A,(j,i),-wg);np.add.at(b,j,wg*y);np.add.at(b,i,-wg*y)
        g2=gamma**2; d=np.arange(ne); A[d,d]+=g2; A[d,ne]-=g2*t;A[ne,d]-=g2*t;A[d,ne+1]-=g2;A[ne+1,d]-=g2
        A[ne,ne]+=g2*(t@t);A[ne,ne+1]+=g2*t.sum();A[ne+1,ne]+=g2*t.sum();A[ne+1,ne+1]+=g2*ne
        A[ne+1,ne+1]+=1e-9;A[0,0]+=1e-3
        x=np.linalg.solve(A,b); seen=np.zeros(ne,bool);seen[i]=True;seen[j]=True; out[k]=np.where(seen,x[:ne],np.nan)
        n,lab=connected_components(coo_matrix((np.ones(len(g)),(i,j)),shape=(ne,ne)),directed=False); nc[k]=len(np.unique(lab[seen])); used[k]=len(g)
        vel[k]=np.polyfit(t[seen],x[:ne][seen],1)[0]
    return eps,t,out,nc,vel,used
