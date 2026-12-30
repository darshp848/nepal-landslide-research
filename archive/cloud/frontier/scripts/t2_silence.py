# T2 silence test. Usage: python t2_silence.py USGS_CACHE OUT_FOLDER
import numpy as np,pandas as pd,sys,os
E=pd.Timestamp('2000-01-01')
mins=lambda d:(pd.Timestamp(d)-E).total_seconds()/60
CTRL=[('2022-01-01','2022-09-01'),('2022-09-01','2023-05-01'),('2023-05-01','2024-01-01'),('2024-01-01','2024-09-01')]
def silences(t,a,b,gap=45):
    """onsets (last value before a gap >= gap) and ends, inside [a,b); a gauge that never comes back counts, end=b"""
    t=np.unique(t[(t>=a)&(t<b)])
    if len(t)==0: return None
    d=np.diff(np.r_[t,b]); i=np.flatnonzero(d>=gap)
    return t[i],np.r_[t,b][i+1],t[0]
def joint(x,y,w=60):
    n=0;used=-1e9;out=[]
    for o in x:
        k=np.flatnonzero(np.abs(y-o)<=w)
        if len(k):
            f=max(o,y[k[0]])
            if f-used>w: out.append(f); used=f
    return out
def both_live(A,B,a,b):
    """minutes with both gauges reporting"""
    ev=[(a,2,0)]
    for s in (A,B):
        ev+= [(a,1,0),(s[2],-1,0)] if s[2]>a else []
        ev+= [(o,1,0) for o in s[0]]+[(e,-1,0) for e in s[1]]
    ev=sorted((t,c) for t,c,_ in ev if c!=2); n=0;last=a;tot=0
    for t,c in ev:
        if n==0: tot+=t-last
        n+=c; last=t
    if n==0: tot+=b-last
    return tot
def load(C,s,w):
    f=f'{C}/{s}_{w}.npy'
    if not os.path.exists(f): return None
    z=np.load(f); return z[:,0] if z.ndim==2 and len(z) else np.array([])
def run(C,out,gap=45,w=60,shift=0):
    P=pd.read_csv(C+'/pairs.csv',dtype=dict(up=str,down=str)).drop_duplicates(['up','down']); rows=[]
    # the last 12 h of each download window are left out: file ends would look like silences
    for p in P.itertuples():
        live=0;ns=0;nj=0;miss=0
        for a0,b0 in CTRL:
            a,b=mins(a0),mins(b0)-720; ta,tb=load(C,p.up,a0),load(C,p.down,a0)
            if ta is None or tb is None: miss+=1; continue
            A,B=silences(ta,a,b,gap),silences(tb,a,b,gap)
            if A is None or B is None: continue
            live+=both_live(A,B,a,b)/525960; ns+=(len(A[0])+len(B[0]))/2; nj+=len(joint(A[0],B[0]+shift,w))
        rows.append(dict(state=p.state,river=p.river,up=p.up,down=p.down,km=p.km,pair_years=live,single=ns,joint=nj,windows_missing=miss))
    return pd.DataFrame(rows)
def disaster(C,states,wfile,wend,a0,b0,gap=45,w=60):
    P=pd.read_csv(C+'/pairs.csv',dtype=dict(up=str,down=str)); P=P[P.state.isin(states)].drop_duplicates(['up','down']); rows=[]
    a,b=mins(wfile),mins(wend); A0,B0=mins(a0),mins(b0)
    for p in P.itertuples():
        ta,tb=load(C,p.up,wfile),load(C,p.down,wfile)
        if ta is None or tb is None: continue
        A,B=silences(ta,a,b,gap),silences(tb,a,b,gap)
        if A is None or B is None: continue
        q=lambda s:s[0][(s[0]>=A0)&(s[0]<B0)]
        x,y=q(A),q(B); j=joint(x,y,w)
        rows.append(dict(state=p.state,river=p.river,up=p.up,down=p.down,single_up=len(x),single_down=len(y),joint=len(j),first_joint_utc=str(E+pd.Timedelta(minutes=j[0]))[:16] if j else ''))
    return pd.DataFrame(rows)
if __name__=='__main__':
    C,out=sys.argv[1:3]
    R=run(C,out); R.to_csv(out+'/t2_pairs_control.csv',index=False)
    D=pd.concat([disaster(C,['NC','TN'],'2024-09-24','2024-10-03','2024-09-26','2024-09-30').assign(event='Helene 2024'),
                 disaster(C,['TX'],'2025-07-02','2025-07-08','2025-07-04','2025-07-05').assign(event='Guadalupe 2025')])
    D.to_csv(out+'/t2_pairs_disaster.csv',index=False)
    G=R[R.pair_years>0.25]; s,j=G.single/G.pair_years,G.joint/G.pair_years
    print('pairs used',len(G),'of',len(R),'pair-years',round(G.pair_years.sum(),1),'missing windows',int(R.windows_missing.sum()))
    print('single silences per gauge-year: median',round(s.median(),2),'mean',round(G.single.sum()/G.pair_years.sum(),2))
    print('joint per pair-year: median',round(j.median(),2),'mean',round(G.joint.sum()/G.pair_years.sum(),2),'IQR',j.quantile([.25,.75]).round(2).tolist(),'share of pairs with none',round((G.joint==0).mean(),2))
    print('single/joint: pooled',round(G.single.sum()/max(G.joint.sum(),1),1),' median-based',round(s.median()/j.median(),1) if j.median()>0 else 'inf')
    print(G.assign(s=s,j=j).groupby('state')[['s','j']].median().round(2))
    print('PASS rate<=2:',j.median()<=2,'PASS 5x rarer (medians, pooled):',(s.median()>=5*j.median()),G.single.sum()>=5*G.joint.sum())
    for k,d in D.groupby('event'): print(k,'pairs',len(d),'any single',int(((d.single_up+d.single_down)>0).sum()),'joint',int((d.joint>0).sum())); print(d[d.joint>0].to_string() if (d.joint>0).any() else '')
    for g,w,sh in ((45,10,0),(45,30,0),(90,60,0),(45,60,7*1440),(45,60,-7*1440)):
        Q=run(C,out,g,w,sh); Q=Q[Q.pair_years>0.25]; print('variant gap',g,'window',w,'shift',sh,'joint per pair-year pooled',round(Q.joint.sum()/Q.pair_years.sum(),2),'median',round((Q.joint/Q.pair_years).median(),2))
