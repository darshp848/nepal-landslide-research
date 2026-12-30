"""Reader extracts, and descriptive checks separate from the frozen runs."""
from run_real import *
z=pd.read_csv('alarms.csv')
z[(z.analysis=='daily')&z.fit_pool.isin(['with','both'])&z.fit_case.isin(['all','major'])].sort_values(['site','date','rule']).to_csv('primary_alarms.csv',index=False)
a=pd.read_csv('packet/veslemannen_alerts.csv')
a=a[a.major_event_during_warning=='no']
v=pulse_rows('Veslemannen','red alerts',[(str(x.year),'',x.red_no,10*x.approx_P1_max_daily_cm) for x in a.itertuples()])
pd.DataFrame(v).rename(columns={'start':'year','peak_date':'red_no','speed':'approx_P1_one_day_mm'}).drop(columns='end').to_csv('reds.csv',index=False)
# The older register's sample. Equality does not break a record.
x=pd.read_csv('pulses.csv')
print('Register peak median and highest',x[x.method=='register'].speed.median(),x[x.method=='register'].speed.max())
# Tabulate each of the 42 phase offsets explicitly, including no warning
w=[]
sites=pd.read_csv('sites.csv')
for row in sites.loc[sites.analysis.str.startswith('step_')&~sites.rule.str.contains('mix')&(sites.N>0)].itertuples():
    q=z[(z.analysis==row.analysis)&(z.site==row.site)&(z.rule==row.rule)&z.fit_case.isin(['all',row.case])&z.fit_pool.isin(['both',row.pool])]
    pos=q[(q.lead>0)&(q.outcome!='possible_partial')]
    for p in range(int(row.analysis[5:])):
        b=pos[pos.phase==p].lead
        w.append(dict(pool=row.pool,case=row.case,site=row.site,step=row.analysis[5:],rule=row.rule,phase=p,days=max(b,default=0)))
pd.DataFrame(w).to_csv('phase_leads.csv',index=False)
# Simple sensitivity to the rule for agreement. Same training definitions for C and F as main.
s=pd.read_csv('sensors.csv')
s=s[(s.sensor=='unanimous')&(s.years>0)].assign(analysis='unanimous_using_main_cutoffs')
summarize(s).to_csv('unanimity.csv',index=False)
# Which day established the guarded record used in the four snapshots?
d=pd.read_csv('daily.csv.gz')
d=d[d.site.isin(D)]
ans=[]
for (s,k),q in d.groupby(['site','sensor']):
    h=q[q.t<=D[s]-90].sort_values(['g','t'],ascending=[False,True])
    if len(h):
        b=h.iloc[0]
        ans.append(dict(site=s,sensor=k,earlier_peak_day=b.date,guarded=b.g,ordinary=b.v))
pd.DataFrame(ans).to_csv('prior_highs.csv',index=False)
# Simple control for very short scored exposure. No cutoff refitting in this diagnostic.
s=sites[(sites.analysis=='daily')&(sites.years>=1)].assign(analysis='at_least_one_scored_year_main_cutoffs')
summarize(s).to_csv('exposure_check.csv',index=False)
# Compact curve points for joining with the two continuous sweeps.
s=sites[sites.analysis.eq('daily')&sites.pool.eq('with')&sites.rule.isin(['B1','B1.5','B2'])]
s[['site','case','rule','years','false','rate','w1','w7','N','days']].to_csv('B_points.csv',index=False)
