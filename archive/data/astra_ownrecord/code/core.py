"""Causal speed calculation. No outcomes or event times."""
import numpy as np, pandas as pd
from numba import njit
DAY=pd.Timedelta(days=1)
EPOCH=pd.Timestamp('1970-01-01')
def days(d):return np.asarray((d-EPOCH).days,dtype=int)
def stamp(i):return (EPOCH+int(i)*DAY).date().isoformat()
def speeds(x,step=1):
    a=x.to_numpy(float)
    norm=lambda v: v[:,0] if a.shape[1]==1 else np.linalg.norm(v,axis=1)
    if step>1:
        v=norm(a-x.shift(step).to_numpy())/step
        return v,v.copy()
    v=norm(a-x.shift(7).to_numpy())/7
    z=x.diff().to_numpy()
    chunks=np.stack([np.roll(z,j,axis=0) for j in range(6,-1,-1)],axis=1)
    mag=chunks[:,:,0] if a.shape[1]==1 else np.linalg.norm(chunks,axis=2)
    largest=chunks[np.arange(len(a)),np.argmax(mag,axis=1)]
    g=np.minimum(v,norm(a-x.shift(7).to_numpy()-largest)/7)
    v[~np.isfinite(mag).all(axis=1)]=np.nan
    g[~np.isfinite(v)]=np.nan
    return v,g
@njit(cache=True)
def histories(t,g,lo):
    # Fenwick tree over sorted value ranks. Future ranks have no weight.
    n=len(t); order=np.argsort(g); rank=np.empty(n,np.int64)
    for j in range(n):rank[order[j]]=j+1
    tree=np.zeros(n+1); cnt=np.zeros(n+1)
    w=2.**((t-t[0])/1826.25)
    tot=0.;i=0;l=0;bit=1
    while bit<n:bit*=2
    m=np.full(n,np.nan);q=m.copy()
    for j in range(n):
        while i<n and t[i]<=t[j]-90:
            p=rank[i];tot+=w[i]
            while p<=n:
                tree[p]+=w[i];cnt[p]+=1;p+=p&-p
            i+=1
        while l<i and t[l]<lo[j]:
            p=rank[l];tot-=w[l]
            while p<=n:
                tree[p]-=w[l];cnt[p]-=1;p+=p&-p
            l+=1
        if l>=i:continue
        p=0;r=0;b=bit;target=.995*tot;need=i-l
        while b:
            if p+b<=n and tree[p+b]<target:
                target-=tree[p+b];p+=b
            if r+b<=n and cnt[r+b]<need:
                need-=int(cnt[r+b]);r+=b
            b//=2
        q[j]=g[order[p]];m[j]=g[order[r]]
    return m,q
def features(x,step=1,cap=0):
    v,g=speeds(x,step);ix=x.index
    dt=days(ix)
    return frame(ix,v,g,ix[0],step,cap,dt%step)
def frame(ix,v,g,first,step,cap,ph,coarse=False):
    dur=step if step>1 else 7
    a=pd.DataFrame(dict(t=days(ix),v=v,g=g,yr=ix.year,mo=ix.month,phase=ph),index=ix).dropna()
    if a.empty:return a.assign(m=np.nan,q=np.nan,u=np.nan,valid=False)
    # Ordinary year-month medians. Truncate the oldest month at the memory boundary.
    req=1 if step>1 else 14
    dt=a.index
    a['m']=a['q']=a['u']=np.nan
    for _,b in a.groupby('phase'):
        t=b.t.to_numpy()
        lo=days((b.index.to_period('M')-12*cap).to_timestamp())+dur if cap else np.full(len(t),-999999)
        m,q=histories(t,b.g.to_numpy(),lo)
        yr=b.yr.to_numpy();mo=b.mo.to_numpy()
        # Integer month key, one median per year, equal year weight.
        key=yr*12+mo-1
        ks,inv,cts=np.unique(key,return_inverse=True,return_counts=True)
        med=b.v.groupby(key).median().to_numpy();med[cts<req]=np.nan
        u=np.full(len(ks),np.nan)
        for j,k in enumerate(ks):
            past=(ks<k)&((k-ks)%12==0)&(np.isfinite(med))
            if cap:past &= ks>=k-12*cap
            if past.sum()<2:continue
            vals=med[past].copy()
            if cap and ks[past][0]==k-12*cap:
                old=(key==k-12*cap)&(t>=lo[np.searchsorted(key,k)])
                if old.sum()<req:vals=vals[1:]
                else:vals[0]=np.median(b.v.to_numpy()[old])
            if len(vals)>=2:u[j]=np.median(vals)
        a.loc[b.index,['m','q','u']]=np.column_stack((m,q,u[inv]))
    a['valid']=(dt>=first+pd.DateOffset(years=2))&(a.u>0)&(a.m>0)&(cap!=1)
    return a
def combine(frames,n):
    # kth largest per-rule score. The A gate is applied before combining.
    rows=[]
    for k,b in frames.items():
        a=b[b.valid];g=a.g.to_numpy();r=g/a.u.to_numpy();gate=r>=3
        rows.append(pd.DataFrame(dict(t=a.t,C=r,B=np.where(gate,g/a.m,0.),F=np.where(gate,g,0.),
                    Q=(gate & (g>1.5*a.q)).astype(float),sensor=k)))
    z=pd.concat(rows,ignore_index=True)
    fields=['C','B','F','Q']
    if z.empty:return pd.DataFrame(columns=fields,index=pd.Index([],name='t',dtype=int))
    vals=z.pivot(index='t',columns='sensor',values=fields)
    N=z.groupby('t').size();good=N>=abs(n)
    res=pd.DataFrame(index=N.index)
    for k in fields:
        a=vals[k].to_numpy()
        if n<0:res[k]=vals[k].min(axis=1)
        elif a.shape[1]<n:res[k]=np.nan
        else:res[k]=np.sort(np.nan_to_num(a,nan=-np.inf),axis=1)[:,-n]
    return res[good]
def runs(t,gap=30):
    if not len(t):return np.array([],int),np.array([],int)
    sep=np.diff(t)>gap
    return t[np.r_[True,sep]],t[np.r_[sep,True]]
def flags(a,rule,k=0):
    if rule=='A':return a.C>=3
    if rule=='C':return a.C>=k
    if rule=='F':return a.F>k
    if rule=='Q':return a.Q>0
    return a.B>float(rule[1:])
