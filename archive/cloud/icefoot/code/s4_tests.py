"""s4: tests and marks, written before any end outline was opened."""
import sys; sys.path.insert(0,'./work/icefoot/code')
from s2_freeze import *
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
FAKE='FAKE' in sys.argv; OUT=W/('fake' if FAKE else 'out'); T_=OUT if FAKE else TB; NB=300 if FAKE else 10000; EDGE=30*1000/(math.pi*500**2)
def ranks(c,l,k,sea=True,nmin=20):
    """rank of each collapse among its own like slopes (ties count half); rows with a missing value are dropped, never set to zero"""
    o=[]; g=dict(tuple(l.groupby('owner')))
    for e in c.itertuples():
        x=getattr(e,k); q=g.get(e.id)
        if q is None or not np.isfinite(x): continue
        if sea is not None: 
            if (e.below>=.5)!=sea or not np.isfinite(e.below): continue
            q=q[(q.below>=.5)==sea] if sea else q[q.below<.5]
        v=q[k].dropna().values
        if len(v)<nmin: continue
        o.append(dict(id=e.id,region=e.region,block=getattr(e,'block',''),value=x,like_mean=v.mean(),n=len(v),rank=(v<x).mean()+.5*(v==x).mean(),v=v))
    return pd.DataFrame(o,columns=['id','region','block','value','like_mean','n','rank','v'])
def boot(t,col='rank',n=NB,seed=SEED):
    rng=np.random.default_rng(seed); v=t[col].values; gs=[[np.flatnonzero((t.region.values==r)&(t.block.values==b)) for b in np.unique(t.block.values[t.region.values==r])] for r in np.unique(t.region.values)]
    return np.percentile([v[np.concatenate([np.concatenate([g[j] for j in rng.integers(0,len(g),len(g))]) for g in gs])].mean() for _ in range(n)],[2.5,97.5])
def perm(t,n=NB,seed=SEED):
    """two-sided: draw one member of each set (the collapse or a like slope) as if it were the collapse"""
    rng=np.random.default_rng(seed); s=np.zeros(n)
    for x,v in zip(t.value,t.v): a=np.r_[x,v]; r=np.array([((v<x).sum()+.5*(v==x).sum()) for x,v in ((a[i],np.delete(a,i)) for i in range(len(a)))])/len(v); s+=rng.choice(r,n)
    s/=len(t); return (1+(np.abs(s-.5)>=abs(t['rank'].mean()-.5)-1e-12).sum())/(n+1)
def line(name,t):
    if len(t)<5: return dict(what=name,n=len(t),mean_rank=t['rank'].mean() if len(t) else np.nan)
    lo,hi=boot(t); return dict(what=name,n=len(t),mean_rank=t['rank'].mean(),lo=lo,hi=hi,p=perm(t),collapse_mean=t.value.mean(),like_mean=t.like_mean.mean())
def testB(c,gd,nboot=1000 if not FAKE else 50):
    C_=pd.read_csv(FZ/'cases.csv',parse_dates=['first','last']); T={}; f2=lambda d,p:np.c_[np.log(np.asarray(d,float)+100),np.asarray(p,float)]
    gk=dict(tuple(gd[gd.below>=.5].groupby(['region','y_start','y_last'])))
    for ri,reg in enumerate(REG):
        k=c[(c.region==reg)&(c.below>=.5)&c.loss.notna()].reset_index(drop=True); E=C_[C_.region==reg]; g=[];rng=np.random.default_rng([SEED,ri])
        for e in k.itertuples():
            q=gk[(reg,e.y_start,e.y_last)]; ev=earlier(E,E[E.id==e.id].iloc[0]); d=near(q.x.values,q.y.values,*ev); g.append((np.log(d+100).astype('f4'),q.loss.values.astype('f4'),rng.choice(len(q),50,replace=False)))
        T[reg]=(k,g)
    def fit(tr,ix):
        X=[];y=[];w=[]
        for r in tr:
            k,g=T[r]; J=ix[r]; J=J[k.slope.values[J]>=30]; a=f2(k.dE.values[J],k.loss.values[J]); b=np.concatenate([np.c_[g[j][0][g[j][2]],g[j][1][g[j][2]]] for j in J]); X+=[a,b]; y+=[np.ones(len(a)),np.zeros(len(b))]; w+=[np.full(len(a),.5/len(a)),np.full(len(b),.5/len(b))]
        w=np.concatenate(w); m=make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=500)).fit(np.concatenate(X),np.concatenate(y),logisticregression__sample_weight=w*len(w)/w.sum()); return m[-1].coef_[0]/m[0].scale_
    def hit(r,co,J):
        k,g=T[r]; h=np.zeros(len(J))
        for a,j in enumerate(J):
            if k.slope.values[j]<30: continue       # not on steep ground: no list can hold it
            s=g[j][0]*co[0]+g[j][1]*co[1]; me=np.log(k.dE.values[j]+100)*co[0]+k.loss.values[j]*co[1]; h[a]=(s>=me).mean()<=.05
        return h
    full={r:np.arange(len(T[r][0])) for r in REG}; rows=[]; near_={r:hit(r,(-1.,0.),full[r]) for r in REG}
    for te in REG:
        co=fit([r for r in REG if r!=te],full); h=hit(te,co,full[te]); rows.append(dict(judged_on=te,n=len(h),under_30_degrees=int((T[te][0].slope<30).sum()),near_inside=int(near_[te].sum()),near_plus_retreat_inside=int(h.sum()),share_near=near_[te].mean(),share_plus=h.mean(),gain=h.mean()-near_[te].mean(),w_distance=co[0],w_retreat=co[1]))
    rows=pd.DataFrame(rows); rng=np.random.default_rng(SEED); GB=[]
    def redraw(r): b=T[r][0].block.values; u=np.unique(b); return np.concatenate([np.flatnonzero(b==x) for x in rng.choice(u,len(u))])
    for _ in range(nboot):
        ix={r:redraw(r) for r in REG}; gg=[]
        for te in REG:
            co=fit([r for r in REG if r!=te],ix); u,n=np.unique(ix[te],return_counts=True); gg.append(((hit(te,co,u)-near_[te][u])*n).sum()/n.sum())
        GB.append(np.mean(gg))
    lo,hi=np.percentile(GB,[2.5,97.5]); pooled=(rows.near_plus_retreat_inside.sum()-rows.near_inside.sum())/rows.n.sum(); return rows,dict(gain=float(rows.gain.mean()),lo=float(lo),hi=float(hi),pooled=float(pooled),no_region_loses=bool((rows.gain>=0).all()))
def verdict(decoy,eye,share_seen,A,B,opposite):
    """order fixed before the run"""
    if not .45<=decoy<=.55: return 'void (decoys)'
    if eye is not None and not eye['pass']: return 'void (check by eye)'
    if share_seen<.30: return 'not testable'
    if B['gain']>=.10 and B['lo']>0 and B['no_region_loses']: v='useful'
    elif A['lo']>.5: v='real but weak'
    elif A['lo']<=.5 and B['hi']<.10: v='drop'
    else: v='undecided'
    return 'undecided' if opposite else v
if __name__=='__main__':
    rd=lambda n:pd.read_parquet(OUT/f'{n}.parquet'); ca,l,d,dl,gd=rd('cases'),rd('likes'),rd('decoys'),rd('decoy_likes'),rd('ground'); c=ca[ca.reason=='used']; ll=l[l.owner.isin(c.id)]; pd.set_option('display.width',250); pd.set_option('display.max_columns',50)
    A=ranks(c,ll,'loss'); rows=[line('PRIMARY share lost, ice still below',A)]; dt_=ranks(d,dl,'loss'); dm=dt_['rank'].mean(); rows.append(line('decoys',dt_))
    sec={k:ranks(c,ll,v) for k,v in dict(twenty_years='loss20',edge_passed_foot='passed',against_itself='self').items()}
    for k,t in sec.items(): rows.append(line('secondary: '+k,t))
    rows.append(line('apart: little ice below',ranks(c,ll,'loss',False))); rows.append(line('all, no regard to ice below',ranks(c,ll,'loss',None)))
    for k,n in dict(loss_back2='one outline further back',net='loss minus gain',loss_of_ice='share of the ice that was there').items(): rows.append(line('variant: '+n,ranks(c,ll,k)))
    for r in REG: rows.append(line('region '+r,A[A.region==r]))
    st=ranks(c[c.strict],ll,'loss'); rows.append(line('STRICT: every picture of the data set ends before the event',st)); q=ca[ca.reason!='used']; rows.append(line('earthquake collapses',ranks(q,l[l.owner.isin(q.id)],'loss',None)))
    late=c[c['first']>=pd.Timestamp('2015-02-01')]; cs,ls=rd('cases_srtm'),rd('likes_srtm'); k=[x for x in cs.columns if x in ls.columns or x in ('id','block')]; sure=pd.concat([ranks(late,ll,'loss'),ranks(cs,ls,'loss')]); rows.append(line('CHECK heights surely older than the event',sure))
    same=A[A.id.isin(sure.id)]; rows.append(line('same cases, main heights',same)); R_=pd.DataFrame(rows)
    p=sorted([(r['what'],r['p']) for r in rows if r['what'].startswith('secondary') and np.isfinite(r.get('p',np.nan))],key=lambda z:z[1]); h=0
    for i,(w,v) in enumerate(p): h=max(h,min(1,v*(len(p)-i))); R_.loc[R_.what==w,'p_holm']=h
    m=ll[ll.below>=.5]; g95=float(np.nanpercentile(m.gain,95)); lim=max(EDGE,g95); seen=float((A.value>lim).mean()) if len(A) else 0.; ls_seen=float((m.loss>lim).mean()); s=seen_n=int((A.value>lim).sum())
    B_,Bg=testB(c,gd); e=TB/'eye_result.json'; eye=json.load(open(e)) if e.exists() and not FAKE else None; a=rows[0]; opp=len(sure)>=5 and (sure['rank'].mean()-.5)*(a['mean_rank']-.5)<0
    v=verdict(dm,eye,seen,a,Bg,opp); strict='not testable' if len(st)<20 or st.region.nunique()<3 else 'see tests'
    J=dict(one_pixel_edge=EDGE,gain95_like_slopes=g95,smallest_retreat=lim,cases_above=seen_n,cases=len(A),share_above=seen,share_like_slopes_above=ls_seen,zero_loss_cases=int((A.value==0).sum()),decoy_mean_rank=float(dm),B=Bg,older_heights_opposite=bool(opp),eye=eye,label_year_verdict=v,strict_cases=len(st),strict_verdict=strict,verdict=v if v.startswith('void') else strict if strict=='not testable' else v,without_eye_check=verdict(dm,None,seen,a,Bg,opp))
    print(R_.round(3).to_string()); print(B_.round(3).to_string()); print(json.dumps(J,indent=1,default=float)); R_.to_csv(T_/'testA.csv',index=False); B_.to_csv(T_/'testB.csv',index=False); json.dump(J,open(T_/'summary.json','w'),indent=1,default=float); A.drop(columns='v').to_csv(T_/'testA_cases.csv',index=False); dt_.drop(columns='v').to_csv(T_/'decoys_ranks.csv',index=False)
