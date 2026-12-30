"""Post-run checks and transparent recombinations of the locked outputs."""
import pandas as pd,numpy as np
from score import *
load=lambda n:pd.read_csv(n+'.csv',float_precision='round_trip')
s=load('sites');summary=load('summary');f=load('fits')
d=s[s.analysis=='daily']
a=load('alarms')
assert not a.duplicated(['site','analysis','rule','fit_pool','fit_case','date','phase']).any()
daily=a[a.analysis=='daily']
# Reconcile all deterministic daily decisions with ledger and training targets
for r in d.itertuples():
    if 'mix' in r.rule:continue
    z=daily[(daily.site==r.site)&(daily.rule==r.rule)&(daily.fit_case.isin(['all',r.case]))&(daily.fit_pool.isin(['both',r.pool]))]
    assert z['false_'+r.case].sum()==r.false
    if r.rule in ['C','F']:
        t=f[(f.analysis=='daily')&(f.site==r.site)&(f.rule==r.rule)&(f.pool==r.pool)&(f.case==r.case)].iloc[0]
        b=d[(d.pool==r.pool)&(d.case==r.case)&(d.site!=r.site)&(d.rule=='B1.5')]
        assert abs(t.target-b.rate.mean())<1e-10
assert (abs(f.target-f.low*(1-f.prob_high)-f.high*f.prob_high)<1e-10).all()
print('All daily false counts reconcile. Every daily training set excludes its target. Every mixed training rate matches to 1e-10.')
c=pd.read_csv('curves.csv.gz',float_precision='round_trip')
z=pd.read_csv('scores.csv.gz',float_precision='round_trip')
_,end=inputs()
# Check irregularly spaced grid points against naive recomputation
for (site,r),v in c.groupby(['site','rule']):
    y=z[z.site==site].set_index('t')
    for u in v.iloc[::max(1,len(v)//60)].itertuples():
        for case in cases:
            m=measure(site,y,r,u.k,day(end[site]),1,case)
            assert m['false']==getattr(u,'false_'+case),(u,m)
            if m['N'] and case=='major':assert u.event_days==m['days']
print('Checked sampled breakpoints against direct onset reconstruction for all 40 curves, four outcome definitions.')
for r in [1,2,5,10]:
    if r==1:assert not load('coverage').query('analysis=="memory_1"').scorable.sum()
# descriptive equal-budget thinning, same probability for every site in a rule
out=[]
for (case,pool),y in summary[summary.analysis=='daily'].groupby(['case','pool']):
    for mix in [False,True]:
        part=y[y.rule.isin(['B1.5','C_mix','F_mix'] if mix else ['B1.5','C','F'])]
        target=part.mean_far.min()
        for v in part.itertuples():
            p=target/v.mean_far
            out.append(dict(case=case,pool=pool,mixed=mix,rule=v.rule,observed_far=v.mean_far,target=target,retain=p,N=v.N,
                 expected_hits=p*v.w1,expected_week=p*v.w7,expected_total_days=p*v.days))
pd.DataFrame(out).to_csv('standardized.csv',index=False)
# Full-data threshold curves for comparison only. Never used to choose held-out cutoffs.
out=[]
for pool in ['with','without']:
 for rule in ['C','F']:
    cv=c[(c.rule==rule)&((c.site!='Preonzo')|(pool=='with'))]
    grid=np.unique(cv.k)
    src=[]
    for site,x in cv.groupby('site'):
        x=x.sort_values('k')
        src.append(x.iloc[np.searchsorted(x.k,grid)].reset_index(drop=True))
    g=pd.DataFrame(dict(k=grid,pool=pool,rule=rule))
    for case in ['major','original','inclusive']:
        g['rate_'+case]=np.mean([x['rate_'+case] for x in src],axis=0)
        for metric in ['w1','w7','days']:
            g[case+'_'+metric]=sum(x['event_'+metric].fillna(0) for x in src if targets(x.site.iloc[0],case))
    out.append(g)
pd.concat(out).to_csv('pooled_curves.csv.gz',index=False)
# Compact reader tables, including exposure when starts are zero
sel=d.query('rule in ["A","B1","B1.5","B2","Q","C","F"]')
def wide(d,index,cols):
    w=d.pivot(index=index,columns='rule',values=cols)
    w.columns=['_'.join(u) for u in w.columns]
    return w.reset_index()
wide(sel,['pool','case','site','years','N'],['false','rate','days']).to_csv('site_comparison.csv',index=False)
wide(load('sensors'),['pool','case','site','sensor','years','N'],['false','rate','days']).to_csv('sensor_comparison.csv',index=False)
sel=sel[sel.N>0].copy()
sel['event']=sel.site.map(ev)
sel['onset']=(sel.event-pd.to_timedelta(sel.event_days,unit='D')).where(sel.event_days>0)
sel[sel.case!='proxy'][['pool','case','site','event','rule','onset','event_days','w1','w7']].to_csv('warning_dates.csv',index=False)
# Explicit missingness and side-by-side major-event results for the memory tests
mem=summary[summary.case.isin(['major','original','inclusive']) & (summary.analysis!='daily')].copy()
for a in ['first_1','first_2','memory_1']:
    z=mem[mem.analysis=='memory_10'].copy();z.analysis=a;z[z.columns[4:]]=np.nan;z.sites=0;z.years=0
    mem=pd.concat([mem,z])
mem.to_csv('memory.csv',index=False)
p=load('pulses')
p.groupby(['site','method']).tail(1).to_csv('pulse_endpoints.csv',index=False)
s=load('simulation');assert np.allclose(s[s.rule.isin(['B','C','F'])].train_far,.1)
print('Simulation calibration at 0.1 confirmed. One-year memory is ineligible.')
