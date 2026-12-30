"""Test A with decoys, secondary scores, test B. Reads only what l3 wrote plus the frozen lists."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from l3_measure import *; from scipy.stats import beta, binom; from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
import warnings; warnings.filterwarnings('ignore'); REG=['STE','GLBA','CHU']
def exact(k,n): return (0. if k==0 else beta.ppf(.025,k,n-k+1), 1. if k==n else beta.ppf(.975,k+1,n-k))
def boot(v,block,reg,fn=np.mean,n=10000,seed=SEED):
    """redraw blocks with replacement inside each survey"""
    v=np.asarray(v,float); rng=np.random.default_rng(seed); S=[]; block=np.asarray(block); reg=np.asarray(reg); gs=[[np.flatnonzero(block==b) for b in np.unique(block[reg==r])] for r in np.unique(reg)]
    for _ in range(n): S.append(fn(v[np.concatenate([np.concatenate([g[j] for j in rng.integers(0,len(g),len(g))]) for g in gs])]))
    return np.nanpercentile(S,[2.5,97.5])
def share(b,block,reg):
    m=np.isfinite(b); x=(b[m]>=.95-1e-9).astype(float); lo,hi=boot(x,block[m],reg[m]); e=exact(int(x.sum()),len(x)); return dict(n=int(m.sum()),above=int(x.sum()),share=x.mean(),lo=lo,hi=hi,exact_lo=e[0],exact_hi=e[1])
def verdict(d): return 'useful' if d['n']>=25 and d['share']>=.25 and d['lo']>.10 else 'drop' if d['hi']<.25 else 'undecided'
def test_a(O):
    c,l,d,dl=[pd.read_parquet(O/f'{n}.parquet') for n in ('cases','likes','decoys','decoy_likes')]
    cols=['E40','E30','E35','E45','cut','low']; t=test_a_table(c,l,cols).merge(c[['id','region','block','first','m_dE']+cols],on='id'); t.loc[pd.to_datetime(t['first'])<'2010-01-01',['low_below','low_rank']]=np.nan
    td=test_a_table(d,dl,cols).merge(d[['id','region','first']],on='id'); td.loc[pd.to_datetime(td['first'])<'2010-01-01',['low_below','low_rank']]=np.nan
    R_=[]; a=t[t.set==1]
    def add(name,q,k): 
        if np.isfinite(q[k+'_below']).sum()==0: return
        s=share(q[k+'_below'].values,q.block.values,q.region.values); rk=q[k+'_rank'].dropna(); m=np.isfinite(q[k+'_rank'].values); lo,hi=boot(q[k+'_rank'].values[m],q.block.values[m],q.region.values[m],np.median,4000)
        R_.append(dict(what=name,score=k,**s,median_rank=rk.median(),rank_lo=lo,rank_hi=hi,lowest5=(rk<=.05).mean()))
    for k in cols: add('all, fully matched',a,k)
    add('first failures',a[a.m_dE>=1000],'E40'); add('repeat failures',a[a.m_dE<1000],'E40'); add('matched on rock and ice only',t[t.set==2],'E40')
    for r in REG: add(r,a[a.region==r],'E40')
    R_=pd.DataFrame(R_); dec=pd.DataFrame([dict(score=k,n=int(np.isfinite(td[k+'_below']).sum()),above=int((td[k+'_below']>=.95-1e-9).sum()),share=(td[k+'_below'].dropna()>=.95-1e-9).mean(),median_rank=td[k+'_rank'].median()) for k in cols])
    p=[]
    for k in ('low','cut'):
        q=R_[(R_.what=='all, fully matched')&(R_.score==k)]; 
        if len(q): p.append((k,binom.sf(q.above.iloc[0]-1,q.n.iloc[0],3/51)))
    p.sort(key=lambda z:z[1]); h=0; H=[]
    for i,(k,v) in enumerate(p): h=max(h,min(1,v*(len(p)-i))); H.append(dict(score=k,p=v,p_holm=h))
    return t,td,R_,dec,pd.DataFrame(H)
# ---------- test B
OLD=['s','s250','relief','tpi','curv','n','e','ez','rk1','rk2','rk3','di','fr']
def bctx(reg):
    g,q=load(reg); Z=q['Z']; ok=np.isfinite(Z); z0=np.where(ok,Z,0.)
    def mean(a,m,rad): dy,dx=disk(rad); k=max(abs(dy).max(),1); K=np.zeros((2*k+1,)*2); K[dy+k,dx+k]=1; from scipy.signal import fftconvolve as fc; n=fc(m.astype(float),K,'same'); return np.where(n>.5,fc(np.where(m,a,0.),K,'same')/np.maximum(n,1),np.nan)
    f={'s':q['S'],'s250':mean(q['S'],np.isfinite(q['S']),250),'tpi':Z-mean(Z,ok,1000),'n':q['N'],'e':q['E'],'di':q['di'],'fr':q['fr']}
    dy,dx=disk(1000); k=dy.max(); fp=np.zeros((2*k+1,)*2,bool); fp[dy+k,dx+k]=True; f['relief']=ndi.maximum_filter(np.where(ok,Z,-1e9),footprint=fp)-ndi.minimum_filter(np.where(ok,Z,1e9),footprint=fp); f['curv']=ndi.laplace(np.where(ok,Z,np.nan))
    E=np.load(W/f'E_{reg}.npz')['E40']; G=pd.read_parquet(P+'ground.parquet'); G=G[G.region==reg]; r,c=g.rc(G.lon.values,G.lat.values); k500=ndi.convolve(ok.astype('f4'),FT,mode='constant')[r,c]; sn=q['sn'][r,c]; m=(sn>=0)&(k500>=.5); D_=pd.DataFrame(dict(cen=sn[m],rk=rock(G).values[m])); D_['w']=1; D_=D_.groupby('cen').agg(rk=('rk','first'),w=('w','sum')).reset_index()
    zg=Z[r,c]; mu,sd=np.nanmean(zg),np.nanstd(zg)
    def table(d):
        i=d.cen.values.astype(int); 
        for k_,v in f.items(): d[k_]=v.ravel()[i]
        d['curv']=d.curv.fillna(0); d['ez']=(Z.ravel()[i]-mu)/sd; rr,cc=np.unravel_index(i,Z.shape); d['X']=(cc+.5)*RES; d['Y']=-(rr+.5)*RES
        for v in (1,2,3): d[f'rk{v}']=(d.rk==v).astype(float)
        d['P']=[primary(E,(a,b),.1) if known(q,a,b,disk(math.sqrt(.1e6/math.pi)),Z.shape)>=.8 else np.nan for a,b in zip(rr,cc)]; return d.dropna(subset=['P','s','s250','ez']).reset_index(drop=True)
    return g,q,table(D_),table
def wq(v,w,q):   # value exceeded by share q of the ground
    o=np.argsort(-v,kind='stable'); return v[o][np.searchsorted(np.cumsum(w[o]),q*w.sum())]
def test_b(nboot=1000):
    C=pd.read_csv(F/'cases_frozen.csv',parse_dates=['first','last']); T={}
    for ri,reg in enumerate(REG):
        g,q,gr,table=bctx(reg); a=C[C.region==reg]; er,ec=g.rc(a.lon,a.lat); a=a.assign(ex=(ec+.5)*RES,ey=-(er+.5)*RES); u=a[a.reason=='used']; ct=table(u[['id','cen','rk','block','first']].reset_index(drop=True)); dg=np.zeros((len(ct),len(gr)),'f4'); dc=[]
        for j,e in ct.iterrows():
            ev=a[(a['last']<=e['first'])&(a.id!=e.id)]; dg[j]=near(gr.X,gr.Y,ev.ex.values,ev.ey.values); dc.append(near([e.X],[e.Y],ev.ex.values,ev.ey.values)[0])
        ct['d']=dc; rng=np.random.default_rng([SEED,ri]); pk=[rng.choice(len(gr),50,p=gr.w/gr.w.sum()) for _ in range(len(ct))]; T[reg]=dict(gr=gr,ct=ct,dg=dg,pk=pk,lost=len(u)-len(ct))
    f2=lambda d,P_: np.c_[np.log(np.asarray(d,float)+100),np.log1p(P_)]
    def fit(tr,kind,idx):
        X=[];y=[];w=[]
        for reg in tr:
            t=T[reg]; J=idx[reg]; xa=f2(t['ct'].d.values[J],t['ct'].P.values[J]) if kind==2 else t['ct'][OLD].values[J]; xb=np.concatenate([f2(t['dg'][j][t['pk'][j]],t['gr'].P.values[t['pk'][j]]) if kind==2 else t['gr'][OLD].values[t['pk'][j]] for j in J])
            X+=[xa,xb]; y+=[np.ones(len(xa)),np.zeros(len(xb))]; w+=[np.full(len(xa),.5/len(xa)),np.full(len(xb),.5/len(xb))]
        w=np.concatenate(w); return make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=500)).fit(np.concatenate(X),np.concatenate(y),logisticregression__sample_weight=w*len(w)/w.sum())
    def inside(reg,m,kind):
        t=T[reg]; ct=t['ct']; w=t['gr'].w.values.astype(float); o=[]
        if kind==3: sg=m.decision_function(t['gr'][OLD].values); th=wq(sg,w,.05); return (m.decision_function(ct[OLD].values)>=th).astype(float)
        for j in range(len(ct)):
            if kind==1: sg=-t['dg'][j]; s=-ct.d[j]
            else: sg=m.decision_function(f2(t['dg'][j],t['gr'].P.values)); s=m.decision_function(f2([ct.d[j]],[ct.P[j]]))[0]
            o.append(float(s>=wq(sg,w,.05)))
        return np.array(o)
    full={r:np.arange(len(T[r]['ct'])) for r in REG}; hits={}; rows=[]; coef=[]
    for te in REG:
        tr=[r for r in REG if r!=te]
        for k in (1,2,3):
            m=None if k==1 else fit(tr,k,full); hits[te,k]=inside(te,m,k); e=exact(int(hits[te,k].sum()),len(hits[te,k])); b=T[te]['ct'].block.values; lo,hi=boot(hits[te,k],b,np.full(len(b),te),n=4000); rows.append(dict(judged_on=te,list=k,n=len(hits[te,k]),lost=T[te]['lost'],inside=int(hits[te,k].sum()),share=hits[te,k].mean(),lo=lo,hi=hi,exact_lo=e[0],exact_hi=e[1]))
            if k==2: coef.append(dict(judged_on=te,distance=m[-1].coef_[0][0],primary=m[-1].coef_[0][1]))
    gain=np.mean([hits[r,2].mean()-hits[r,1].mean() for r in REG]); rng=np.random.default_rng(SEED); GB=[]
    # scoring all ground once per case is the slow part, so each training redraw is a new fit but ground is scored on 6,000 weighted cells
    sub={r:np.random.default_rng([SEED,7,i]).choice(len(T[r]['gr']),min(6000,len(T[r]['gr'])),False) for i,r in enumerate(REG)}
    def redraw(r):
        b=T[r]['ct'].block.values; u=np.unique(b); return np.concatenate([np.flatnonzero(b==x) for x in rng.choice(u,len(u))])
    for _ in range(nboot):
        idx={r:redraw(r) for r in REG}; g_=[]
        for te in REG:
            t=T[te]; m=fit([r for r in REG if r!=te],2,idx); co=m[-1].coef_[0]/m[0].scale_; J=idx[te]; s_=sub[te]; w=t['gr'].w.values[s_].astype(float); LP=co[1]*np.log1p(t['gr'].P.values[s_]); u,cn=np.unique(J,return_counts=True); h=[]
            for j in u: h.append(float(co@f2([t['ct'].d[j]],[t['ct'].P[j]])[0]>=wq(co[0]*np.log(t['dg'][j][s_]+100.)+LP,w,.05)))
            g_.append((np.array(h)*cn).sum()/cn.sum()-hits[te,1][J].mean())
        GB.append(np.mean(g_))
    lo,hi=np.percentile(GB,[2.5,97.5]); rows=pd.DataFrame(rows); ok2=(rows[rows.list==2].share>=.3).all(); return rows,dict(gain=gain,lo=lo,hi=hi,useful=bool(ok2 and lo>0)),pd.DataFrame(coef),{r:hits[r,k] for r in REG for k in [2]}
if __name__=='__main__':
    O=W/'out'; TB=pathlib.Path('./work/results/landform/tables'); TB.mkdir(exist_ok=True)
    t,td,R_,dec,sec=test_a(O); p=R_[(R_.what=='all, fully matched')&(R_.score=='E40')].iloc[0]; dv=dec[dec.score=='E40'].share.iloc[0]
    pd.set_option('display.width',250); print(R_.round(3).to_string()); print(dec.round(3).to_string()); print(sec.round(4).to_string())
    print('TEST A:', 'VOID' if dv>.08 else verdict(p),'| decoys above',round(dv,3))
    t.to_csv(TB/'testA_cases.csv',index=False); td.to_csv(TB/'testA_decoys.csv',index=False); R_.to_csv(TB/'testA_summary.csv',index=False); dec.to_csv(TB/'decoy_summary.csv',index=False); sec.to_csv(TB/'secondary_p.csv',index=False)
    rows,gn,co,_=test_b(); print(rows.round(3).to_string()); print('TEST B gain',gn); print(co.round(2).to_string()); rows.to_csv(TB/'testB.csv',index=False); co.to_csv(TB/'testB_weights.csv',index=False); json.dump({k:(float(v) if k!='useful' else v) for k,v in gn.items()},open(TB/'testB_gain.json','w'))
