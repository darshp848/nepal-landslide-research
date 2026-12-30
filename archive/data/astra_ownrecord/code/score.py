from streams import *
import bisect,collections
def day(s):return int((pd.Timestamp(s)-EPOCH).days)
D={s:day(d) for s,d in ev.items()}
def targets(s,case):
    if s=='Preonzo':return [D[s]]+([day('2010-05-09')] if case=='proxy' else [])
    if s=='Veslemannen':return [] if case=='original' else [D[s]]
    if s in ('Grabengufer','Laengenschnee') and case in ('inclusive','proxy'):return [D[s]]
    return []
def known(s,t,end):
    return (t<=end-90)|(s in ('Preonzo','Veslemannen'))|((s in D)&(t<D.get(s,0))&(t>=D.get(s,0)-90))
def outcome(s,t,end):
    for a in [D.get(s,-999999),day('2010-05-09') if s=='Preonzo' else -999999]:
        if 1<=a-t<=90:
            return ('possible_partial' if a==day('2010-05-09') else 'major' if s=='Preonzo' else 'boundary' if s=='Veslemannen' else 'local'),a-t
    return ('false' if known(s,t,end) else 'censored'),0
def assess(s,t,end,case):
    false=0;leads={d:0 for d in targets(s,case)}
    for j in t:
        ok=False
        for d in leads:
            if 1<=d-j<=90:leads[d]=max(leads[d],d-j);ok=True
        if not ok and known(s,j,end):false+=1
    return false,list(leads.values())
def starts(a,rule,k,step):
    t=a.index[flags(a,rule,k)].to_numpy(int)
    if step==1:return [runs(t)]
    return [runs(t[t%step==p]) for p in range(step)]
def curve(s,a,rule,end,step):
    # Insert hits from large scores down. A bridging hit can erase an onset.
    v=a[rule].to_numpy();t=a.index.to_numpy(int);order=np.argsort(-v)
    series=[[] for i in range(step)];on=[set() for i in series]
    f=np.zeros(4,int);tot=0;cases=['major','original','inclusive','proxy']
    days_by_case=[targets(s,c) for c in cases]
    def change(j,sign):
        nonlocal tot
        tot+=sign
        if known(s,j,end):
            for u,dd in enumerate(days_by_case):
                if not any(1<=d-j<=90 for d in dd):f[u]+=sign
    def point(k):
        ans=dict(site=s,rule=rule,k=k,onsets=tot)
        for j,c in enumerate(cases):ans['false_'+c]=f[j]
        for name,d in [('event',D.get(s)),('proxy',day('2010-05-09') if s=='Preonzo' else None)]:
            if d is not None:
                leads=[max([d-i for i in b if 1<=d-i<=90],default=0) for b in on]
                ans[name+'_days']=np.mean(leads)
                for L in [1,7]:ans[name+'_w'+str(L)]=np.mean(np.array(leads)>=L)
        return ans
    data=[point(np.inf)]
    for j,i in enumerate(order):
        if v[i]<=0:break
        z=t[i];p=z%step;b=series[p];l=bisect.bisect_left(b,z)
        if not l or z-b[l-1]>30:
            on[p].add(z);change(z,1)
        if l<len(b) and b[l]-z<=30 and b[l] in on[p]:
            on[p].remove(b[l]);change(b[l],-1)
        b.insert(l,z)
        if j+1==len(order) or v[order[j+1]]!=v[i]:
            data.append(point(v[i] if rule=='C' else np.nextafter(v[i],-np.inf)))
    return pd.DataFrame(data).iloc[::-1].reset_index(drop=True)
def fit(training,target):
    grid=np.unique(np.concatenate([x for x,y in training]))
    rates=np.mean([y[np.searchsorted(x,grid)] for x,y in training],axis=0)
    j=np.lexsort((grid,rates,np.round(abs(rates-target),12)))[0]
    below=np.flatnonzero(rates<=target+1e-12);above=np.flatnonzero(rates>=target-1e-12)
    l=below[np.argmax(rates[below])] if len(below) else j
    h=above[np.argmin(rates[above])] if len(above) else j
    w=(target-rates[l])/(rates[h]-rates[l]) if rates[h]-rates[l]>1e-12 else 0.
    return dict(k=grid[j],train=rates[j],target=target,klo=grid[l],khi=grid[h],low=rates[l],high=rates[h],prob_high=np.clip(w,0,1))
cases=['major','original','inclusive','proxy']
fixed=['A','B1','B1.5','B2','Q']
def measure(s,a,rule,k,end,step,case):
    pairs=starts(a,rule,k,step)
    f=0;leads=[]
    for st,last in pairs:
        n,L=assess(s,st,end,case);f+=n;leads.append(L)
    den=known(s,a.index.to_numpy(int),end).sum()*step/365.25
    L=np.array(leads).T
    return dict(years=den/step,false=f/step,rate=f/den if den else np.nan,N=len(L),
        w1=(L>=1).sum()/step,w7=(L>=7).sum()/step,days=L.sum()/step,
        event_days=L[0].mean() if len(L) else np.nan,events_with_data=sum(any(1<=d-t<=90 for t in a.index) for d in targets(s,case)))
def emit(log,s,a,method,rule,k,end,step,case='all',pool='both'):
    for p,(st,last) in enumerate(starts(a,rule,k,step)):
        for t,l in zip(st,last):
            typ,lead=outcome(s,t,end)
            log.append(dict(site=s,date=stamp(t),rule=rule,outcome=typ,lead=lead,last_hit=stamp(l),expire=stamp(l+30),
              analysis=method,step=step,phase=p,fit_case=case,fit_pool=pool,k=k,
              false_major=int(typ not in ('major','boundary','censored')),false_original=int(typ not in ('major','censored')),
              false_inclusive=int(typ in ('false','possible_partial')),false_proxy=int(typ=='false')))
def evaluate(panel,ends,step,analysis,log,rows,fits,curves,extras={}):
    main={s:a for s,a in panel.items() if len(a) and known(s,a.index.to_numpy(int),ends[s]).sum()}
    cv={};base={}
    run_cases=cases if analysis=='daily' else cases[:3]
    for s,a in main.items():
        for r in fixed:
            emit(log,s,a,analysis,r,0,ends[s],step)
            for c in run_cases:base[s,r,c]=measure(s,a,r,0,ends[s],step,c)
        for r in ['C','F']:
            v=curve(s,a,r,ends[s],step)
            cv[s,r]=v
            if analysis=='daily':
                v['years']=base[s,'A','major']['years']
                for c in cases:v['rate_'+c]=v['false_'+c]/v.years
                curves.append(v)
    for pool in ['with','without']:
        sites=[s for s in main if pool=='with' or s!='Preonzo']
        for c in run_cases:
            for s in sites:
                train=[u for u in sites if u!=s]
                pref=dict(analysis=analysis,case=c,pool=pool,site=s)
                for r in fixed:rows.append(dict(**pref,rule=r,**base[s,r,c]))
                if not train:continue
                for r in ['C','F']:
                    target=np.mean([base[u,'B1.5',c]['rate'] for u in train])
                    tr=[(cv[u,r].k.to_numpy(),cv[u,r]['false_'+c].to_numpy()/(base[u,'A',c]['years']*step)) for u in train]
                    f=fit(tr,target)
                    fits.append(dict(**pref,rule=r,train_sites=len(train),**f))
                    emit(log,s,main[s],analysis,r,f['k'],ends[s],step,c,pool)
                    def metrics(k):return measure(s,main[s],r,k,ends[s],step,c)
                    rows.append(dict(**pref,rule=r,**metrics(f['k'])))
                    v1,v2=metrics(f['klo']),metrics(f['khi'])
                    w=f['prob_high']
                    rows.append(dict(**pref,rule=r+'_mix',**{k:v1[k]*(1-w)+v2[k]*w for k in v1}))
    return main
def summarize(df):
    out=[]
    for k,g in df.groupby(['analysis','pool','case','rule']):
        v=g[['w1','w7','N','days','events_with_data']].sum()
        out.append(dict(zip(['analysis','pool','case','rule'],k),sites=len(g),years=g.years.sum(),mean_far=g.rate.mean(),false=g.false.sum(),**v.to_dict(),
          share1=v.w1/v.N if v.N else np.nan,share7=v.w7/v.N if v.N else np.nan))
    return pd.DataFrame(out)
