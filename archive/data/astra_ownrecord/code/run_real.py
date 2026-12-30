from score import *
from pathlib import Path
def snapshots(frames):
    snap=[]
    def add(s,k,b,mode,kind):
        d=ev[s];h=b[b.t<=D[s]-90]
        old=h.g.max()
        for L in [30,7,3,1]:
            at=d-L*DAY
            a=b[b.index<=at] if mode=='published' else b[b.index==at]
            x=a.iloc[-1] if len(a) else pd.Series(dict(v=np.nan,g=np.nan,u=np.nan,m=np.nan,valid=False))
            def div(v,b):return v/b if b>0 else np.nan
            snap.append(dict(site=s,sensor=k,kind=kind,event=str(d.date()),lead=L,mode=mode,observed=str(a.index[-1].date()) if len(a) else '',
              v=x.v,g=x.g,max_D90=old,usual=x.u,rolling_max=x.m,eligible=x.valid,
              g_over_max=div(x.g,old),g_over_usual=div(x.g,x.u),v_over_max=div(x.v,old),v_over_usual=div(x.v,x.u),
              g_over_rolling=div(x.g,x.m),raw_max_D90=h.v.max(),v_over_raw_max=div(x.v,h.v.max())))
    for s in ['Preonzo','Veslemannen','Grabengufer','Laengenschnee']:
        for k,b in frames[s].items():add(s,k,b,'daily','local' if s in ['Grabengufer','Laengenschnee'] else 'major or boundary')
    for i in [*range(45,52),26,28,29,31,32]:
        s='Stampa' if i>=45 else 'Veslemannen'
        x=daily(i);x=x[x.index<ev[s]].asfreq('D')
        add(s,idx[i]['id'],features(x),'daily','short')
    for i in range(4):
        x=series(i);ix=pd.DatetimeIndex(ev["Vajont"]+pd.to_timedelta(np.ceil(x.t_days),unit="d"))
        a=pd.DataFrame(dict(t=days(ix),v=x.value.to_numpy(),g=np.nan,u=np.nan,m=np.nan,valid=False),index=ix)
        add('Vajont',idx[i]['id'],a,'published','short, issue time rounded up')
        for row in snap[-4:]:
            vals=x[x.t_days<=-row['lead']]
            row['actual_lead']= -vals.t_days.iloc[-1] if len(vals) else np.nan
    e=pd.read_csv('packet/episodes.csv')
    for r in e[(e.outcome=='fell')&(e.entry=='failure')].itertuples():
        for L in (30,7,3,1):snap.append(dict(site=r.name,kind='failure-selected',lead=L,event=r.end,mode='no movement file',eligible=False))
    return pd.DataFrame(snap)
def pulses(s,a,method):
    # F score is the weaker agreeing guarded speed among A channels
    st,en=runs(a.index[a.C>=3].to_numpy(int),7);out=[]
    for j,l in zip(st,en):
        later=a.loc[l+1:l+14]
        if not (later.C<3).any() or any(1<=d-j<=90 for d in targets(s,'major')):continue
        v=a.loc[j:l,'F'];out.append((stamp(j),stamp(l),stamp(v.idxmax()),v.max()))
    return pulse_rows(s,method,out)
def pulse_rows(s,method,data):
    prob=np.array([1.]);peak=-np.inf;count=0;H=0.;out=[]
    for i,(j,l,t,v) in enumerate(data,1):
        prob=np.convolve(prob,[1-1/i,1/i]);H+=1/i
        lo,hi=np.searchsorted(np.cumsum(prob),[.025,.975])
        new=v>peak;peak=max(peak,v);count+=int(new)
        out.append(dict(site=s,method=method,start=j,end=l,peak_date=t,speed=v,n=i,new=new,records=count,H=H,lo=lo,hi=hi,upper_tail=prob[count:].sum()))
    return out
def coarse_panel(log):
    out=[];grp=collections.defaultdict(dict)
    for step,k,b in coarse():grp[step][k]=b
    for step,fs in grp.items():
        for k,a in [('matched',combine(fs,min(len(fs),2)))]+[(k,combine({k:f},1)) for k,f in fs.items()]:
            end=max(day(b.index[-1]) for b in fs.values())
            for r in fixed:
                emit(log,'La Clapiere',a,'native_'+str(step)+'_'+k,r,0,end,1)
                m=measure('La Clapiere',a,r,0,end,1,'major')
                m['years']*=step;m['rate']/=step
                out.append(dict(panel=step,sensor=k,rule=r,**m))
    return pd.DataFrame(out)
def main():
    src,last=inputs();ends={s:day(d) for s,d in last.items()}
    log=[];rows=[];fits=[];curves=[];pls=[];single=[];coverage=[]
    def save(df,name):df.to_csv(name,index=False)
    for step,cap in [(1,0),(1,1),(1,2),(1,5),(1,10),(6,0),(12,0),(24,0)]:
        label='daily' if step==1 and not cap else ('memory_'+str(cap) if cap else 'step_'+str(step))
        print(label,flush=True)
        fs={s:{k:features(x,step,cap) for k,x in data.items()} for s,data in src.items()}
        need={s:min(2,len(set(k.split('_')[0] if not k.startswith('crack') else k for k in f))) for s,f in fs.items()}
        panel={s:combine(f,need[s]) for s,f in fs.items()}
        for s,a in panel.items():
            coverage.append(dict(site=s,analysis=label,need=need[s],days_or_pairs=len(a),scorable=known(s,a.index.to_numpy(int),ends[s]).sum(),
            dates_within_90d=sum(1<=D.get(s,0)-j<=90 for j in a.index),eligible_phases=len(set(j%step for j in a.index if 1<=D.get(s,0)-j<=90))))
        if cap==1:continue
        main=evaluate(panel,ends,step,label,log,rows,fits,curves)
        if label!='daily':continue
        save(snapshots(fs),'collapse.csv')
        save(pd.concat([b.assign(site=s,sensor=k) for s,f in fs.items() for k,b in f.items()]).rename_axis('date').reset_index(),'daily.csv.gz')
        save(pd.concat([a.assign(site=s) for s,a in panel.items()]).reset_index(),'scores.csv.gz')
        ft={(z['site'],z['rule'],z['case'],z['pool']):z['k'] for z in fits}
        for s,f in fs.items():
            pls.extend(pulses(s,panel[s],'agreement'))
            for k,a in [('unanimous',combine(f,-need[s]))]+[(k,combine({k:b},1)) for k,b in f.items()]:
                pls.extend(pulses(s,a,k))
                for r in fixed+['C','F']:
                    for pool in ['with','without']:
                        if pool=='without' and s=='Preonzo':continue
                        for case in cases:
                            if r in ['C','F'] and (s,r,case,pool) not in ft:continue
                            cut=ft.get((s,r,case,pool),0)
                            if r in ['C','F'] or (pool=='with' and case=='major'):
                                emit(log,s,a,k,r,cut,ends[s],1,case if r in ['C','F'] else 'all',pool if r in ['C','F'] else 'both')
                            single.append(dict(site=s,sensor=k,case=case,pool=pool,rule=r,k=cut,**measure(s,a,r,cut,ends[s],1,case)))
        for n in [1,2,5,10]:
            early={s:a[a.index<day(min(x.index[0] for x in src[s].values())+pd.DateOffset(years=n))] for s,a in panel.items()}
            for s,a in early.items():
                coverage.append(dict(site=s,analysis='first_'+str(n),need=need[s],days_or_pairs=len(a),scorable=known(s,a.index.to_numpy(int),ends[s]).sum(),dates_within_90d=sum(1<=D.get(s,0)-j<=90 for j in a.index)))
            if n>2:
                temp=[]
                # Installation cohorts score only onsets observed in their first N years.
                evaluate(early,ends,1,'first_'+str(n),log,temp,fits,curves)
                for v in temp:
                    s=v['site']
                    if s in ev and ev[s]>=min(x.index[0] for x in src[s].values())+pd.DateOffset(years=n):
                        for name in ('N','w1','w7','days','events_with_data'):v[name]=0
                        v['event_days']=np.nan
                rows.extend(temp)
    e=pd.read_csv('packet/episodes.csv')
    e=e[(e.slope_id=='PRE')&(e.outcome=='slowed down')].sort_values('start')
    pls.extend(pulse_rows('Preonzo','register',[(a.start,a.end,'',a.peak_speed) for a in e.itertuples()]))
    save(coarse_panel(log),'coarse.csv')
    for z,n in [(log,'alarms'),(rows,'sites'),(fits,'fits'),(single,'sensors'),(coverage,'coverage'),(pls,'pulses')]:save(pd.DataFrame(z),n+'.csv')
    save(pd.concat(curves),'curves.csv.gz')
    save(summarize(pd.DataFrame(rows)),'summary.csv')
if __name__=='__main__':main()
