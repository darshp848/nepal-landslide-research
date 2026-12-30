"""Tables from the counted rings. usage: python 09_summary.py COUNT_DIR rivers.csv OUT_DIR"""
import sys,pickle,numpy as np,pandas as pd
from scipy.stats import chi2
C,RV,O=sys.argv[1:4]; rng=np.random.default_rng(20261224)
X=pd.read_csv(C+'/rings.csv',parse_dates=['alarm_utc']); E=pd.read_csv(C+'/exposure.csv'); L=pd.read_csv(C+'/silences.csv'); V=pd.read_csv(RV); E=E.merge(V[['river_id','river','state','up','dn','river_km','slope_m_per_km','group']],on='river_id')
X=X.merge(V[['river_id','group']],on='river_id'); X['kind']=np.where(X.in_storm_window,'storm window',np.where(X.high_water,'possible true ring','false alarm')); Fa=X[X.kind=='false alarm'].copy()
Fa['season']=Fa.alarm_utc.dt.month.map(lambda m:{12:'DJF',1:'DJF',2:'DJF',3:'MAM',4:'MAM',5:'MAM',6:'JJA',7:'JJA',8:'JJA'}.get(m,'SON')); Fa['week']=(Fa.alarm_utc-pd.Timestamp('2023-10-01')).dt.days//7
pois=lambda n,T:((chi2.ppf(.025,2*n)/2/T if n else 0.),chi2.ppf(.975,2*n+2)/2/T)
# one row a river
T=E.copy()
for r in 'abcd':
    T['false_'+r]=T.river_id.map(Fa[Fa.rule==r].groupby('river_id').size()).fillna(0).astype(int); T['false_'+r+'_per_year']=(T['false_'+r]/T.river_years).round(2)
    T['possible_true_'+r]=T.river_id.map(X[(X.rule==r)&(X.kind=='possible true ring')].groupby('river_id').size()).fillna(0).astype(int)
    T['in_storm_windows_'+r]=T.river_id.map(X[(X.rule==r)&(X.kind=='storm window')].groupby('river_id').size()).fillna(0).astype(int)
T.round(3).to_csv(O+'/alarm_table.csv',index=False)
# rates with intervals
rows=[]
for g in ('judged','pilot'):
    t=T[T.group==g]; ty=t.river_years.sum(); wk=np.arange(157)
    for r in 'abcd':
        f=Fa[(Fa.rule==r)&(Fa.group==g)]; n=len(f); v=t['false_'+r].values; y=t.river_years.values
        ix=rng.integers(0,len(t),(4000,len(t))); br=v[ix].sum(1)/y[ix].sum(1); w=f.groupby('week').size().reindex(wk,fill_value=0).values; bw=w[rng.integers(0,157,(4000,157))].sum(1)/ty
        rows.append(dict(group=g,rule=r,rivers=len(t),river_years=round(ty,1),false_alarms=n,per_river_year=round(n/ty,3),river_lo=round(np.quantile(br,.025),3),river_hi=round(np.quantile(br,.975),3),week_lo=round(np.quantile(bw,.025),3),week_hi=round(np.quantile(bw,.975),3),poisson_lo=round(pois(n,ty)[0],3),poisson_hi=round(pois(n,ty)[1],3),rivers_with_none=int((v==0).sum()),worst_river=round((v/y).max(),2),median_river=round(np.median(v/y),2),possible_true=int(t['possible_true_'+r].sum())))
pd.DataFrame(rows).to_csv(O+'/rates.csv',index=False)
j=Fa[Fa.group=='judged']; tj=T[T.group=='judged']
s=[]
for r in 'abcd':
    for k in ('DJF','MAM','JJA','SON'): n=int(((j.rule==r)&(j.season==k)).sum()); y=tj['ry_'+k].sum(); s.append(dict(rule=r,split='season',value=k,false_alarms=n,river_years=round(y,1),per_river_year=round(n/y,2)))
    for k in ('network','storm','frost','maintenance possible','unknown'): n=int(((j.rule==r)&(j.cause==k)).sum()); s.append(dict(rule=r,split='cause',value=k,false_alarms=n,river_years=round(tj.river_years.sum(),1),per_river_year=round(n/tj.river_years.sum(),3)))
pd.DataFrame(s).to_csv(O+'/season_cause.csv',index=False)
# silences by reporting interval, all rivers, and the reporting-interval calculation
A=pickle.load(open(C+'/arrivals.pkl','rb')); lab=dict(zip(E.up,E.I_up)); lab.update(dict(zip(E.dn,E.I_dn)))
import importlib.util,os
sp=importlib.util.spec_from_file_location('r',os.path.join(os.path.dirname(os.path.abspath(__file__)),'03_rules.py')); R=importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
q=[]; surv={}
for I in (15.,60.):
    gs=[g for g in A if lab.get(g)==I]; yrs=0; miss=0; n=0; out=[]
    for g in gs:
        r=A[g][0]; d=np.diff(r); d=d[d<72*60]; k=np.round(d/I)-1; yrs+=d.sum()/1440/365.25; n+=len(d)+k.clip(0).sum(); miss+=(k==1).sum(); out+=list(d[k>=1]-I)   # minutes with nothing beyond the normal spacing
    out=np.array(out); surv[I]=(np.array([(out>x).sum()/yrs for x in (15,30,60,120,240,480,960)]),yrs)
    q.append(dict(interval_min=I,gauges=len(gs),gauge_years=round(yrs,1),reports=int(n),single_reports_lost=int(miss),chance_a_report_is_lost_alone=miss/n if n else np.nan,silences_per_gauge_year=round((out>I+10).sum()/yrs,2) if yrs else np.nan))
pd.DataFrame(q).to_csv(O+'/by_interval_measured.csv',index=False)
tt=np.array([15,30,60,120,240,480,960.]); S=pd.DataFrame(dict(outage_longer_than_min=tt,per_gauge_year_15min_gauges=surv[15.][0].round(3),per_gauge_year_60min_gauges=surv[60.][0].round(3))); S.to_csv(O+'/outage_lengths.csv',index=False)
y15=surv[15.][0]; ok=(tt>=30)&(y15>0); be,al=np.polyfit(np.log(tt[ok]),np.log(y15[ok]),1); N=lambda t:np.exp(al)*t**be; p=q[0]['chance_a_report_is_lost_alone']
rb=[r for r in rows if r['group']=='judged']; ra,rbb,rc=[x['per_river_year'] for x in rb[:3]]; km=tj.river_km.median(); win=lambda D:km*1000/3/60-km*1000/15/60+2*D
c=[]
for D in (1,5,10,60):
    lasting=N(D+10); lost=525960/D*p*p; base=N(70.)
    # two gauges fall silent together mostly for a shared reason, so paired rings are taken to grow in step with single ones:
    # low = lasting outages only, and a shorter reporting interval also narrows the delays that fit; high = lost packets too, no narrowing
    m=lasting/base*win(D)/win(60); f2=(lasting+lost)/base
    c.append(dict(report_every_min=D,rule_a_low_per_gauge_year=round(lasting,1),rule_a_high_per_gauge_year=round(lasting+lost,1),rule_bc_low_per_river_year=round(rc*m,1),rule_bc_high_per_river_year=round(rc*f2,1),minutes_from_water_to_alarm_mean=round(1.5*D+10,1),minutes_from_water_to_alarm_longest=2*D+10,left_for_town_20km_below_at_5ms=round(20000/5/60-(1.5*D+10)),left_for_town_20km_below_at_15ms=round(20000/15/60-(1.5*D+10))))
pd.DataFrame(c).to_csv(O+'/interval_calculation.csv',index=False); print('fit exponent',round(be,2),'chance a 15-min report is lost',p)
for f in ('rates','season_cause','by_interval_measured','outage_lengths','interval_calculation'): print(f); print(pd.read_csv(f'{O}/{f}.csv').to_string())
