# Step 5: tables. Run from results/. Writes netalarm_cases.csv, netalarm_quiet.csv, false_level1.csv, rates.json in netalarm/
exec(open('netalarm/scripts/na_lib.py').read())
import re
PARTIAL=globals().get('PARTIAL',False)
W=pd.read_csv(NC+'/world.csv').drop_duplicates('id'); W['t']=[U(x).timestamp for x in W.time] if len(W)<20000 else pd.to_datetime(W.time,format='ISO8601',utc=True).map(lambda x:x.timestamp()); W=W.sort_values('t'); WT=W.t.values
def listed(t,lat,lon,m):
    """listed quake of magnitude >= m whose P wave passed the place between 60 min before and 90 s after time t (largest)"""
    q=W.iloc[np.searchsorted(WT,t-3600-1300):np.searchsorted(WT,t+120)]; q=q[q.mag>=m]
    if not len(q): return None
    p=q.t.values+ptime(dist_km(lat,lon,q.latitude.values,q.longitude.values)/111.19); q=q[(p-90<=t)&(t<=p+3600)]
    if not len(q): return None
    e=q.loc[q.mag.idxmax()]; return f"M{e.mag:.1f} {e.place}"
J={}
# ---- cases
c=pd.read_csv('netalarm/case_runs.csv'); old=pd.read_csv('notquake/cases_scored.csv')[['case','quake_same_time']]; c=c.merge(old,on='case',how='left')
for lab in 'ab':
    c[lab+'_struck_by']=[listed(U(r.time_utc).timestamp+getattr(r,lab+'_delay_s'),*map(float,r.centre.split()),5.5) if getattr(r,lab+'_caught') is True else None for r in c.itertuples()]
u=c[c.usable>=3].copy(); u['a_caught']=u.a_caught.astype(bool); u['b_caught']=u.b_caught.astype(bool)
def share(d,col): k,n=int(d[col].sum()),len(d); return dict(k=k,n=n,pct=100*k/n if n else None,lo=100*cp(k,n)[0],hi=100*cp(k,n)[1]) if n else dict(k=0,n=0)
def place(d):
    """first case in time of each place (within 20 km)"""
    out=[]
    for r in d.sort_values('time_utc').itertuples():
        if all(km(r.lat,r.lon,q.lat,q.lon)>20 for q in out): out.append(r)
    return d[d.case.isin([r.case for r in out])]
main=u[(u.set=='new')&(u.volume_Mm3>=10)]; other=u[u.set!='new']
fresh=main[[all(km(r.lat,r.lon,q.lat,q.lon)>20 for q in c[c.set!='new'].itertuples()) for r in main.itertuples()]]
G=dict(main=main,main_once_per_place=place(main),main_at_places_never_used=fresh,new_all_sizes=u[u.set=='new'],new_below_10=u[(u.set=='new')&(u.volume_Mm3<10)],development=u[u.set=='development'],development_10=u[(u.set=='development')&(u.volume_Mm3>=10)],seen=u[u.set=='seen'],all_10=u[u.volume_Mm3>=10],all_10_once_per_place=place(u[u.volume_Mm3>=10]))
for g,d in G.items():
    J[g]={'a':share(d,'a_caught'),'b':share(d,'b_caught'),'a_strict':share(d.assign(x=d.a_caught_strict.astype(bool)),'x'),'a_after_check':share(d.assign(x=d.a_caught&d.a_struck_by.isna()),'x')}
    h=d[d.a_caught]; J[g].update(delay_median=h.a_delay_s.median(),delay_min=h.a_delay_s.min(),delay_max=h.a_delay_s.max(),within50=share(h.assign(x=h.a_error_km<=50),'x'),error_median=h.a_error_km.median(),cancelled=int(h.a_cancelled.sum()))
J['by_stations']={}
for g,d in (('main',main),('all_10',u[u.volume_Mm3>=10])):
    J['by_stations'][g]={n:int(d['n%d'%n].where(d['n%d'%n].notna(),d.a_caught).astype(bool).sum()) for n in range(3,9)}     # a case with fewer stations keeps its own result
J['causes']={g:d[~d.a_caught].a_cause.value_counts().to_dict() for g,d in (('main',main),('new_all_sizes',u[u.set=='new']),('all',u))}
B=[0,50,100,150,200,300]
J['third_km']={g:{f'{a}-{b}':(int(d[(d.third_km>=a)&(d.third_km<b)].a_caught.sum()),int(((d.third_km>=a)&(d.third_km<b)).sum())) for a,b in zip(B[:-1],B[1:])} for g,d in (('main',main),('all_10',u[u.volume_Mm3>=10]),('new_all_sizes',u[u.set=='new']))}
# ---- quiet days
N={n['k']:n for n in json.load(open(C+'/networks.json'))}; Q=[json.loads(l) for l in open(C+'/quiet.jsonl')]; FA=[]; D=[]
E=pd.read_csv(NC+'/Events.csv') if os.path.exists(NC+'/Events.csv') else None
for x in Q:
    n=N[x['k']]; top=str(len(n['stations']))
    D.append(dict(network=x['place'],case=x['case'],day=x['day'],stations_with_data=x['stations'],mean_stations_ok=round(x['ok_mean_'+top],2),live_h=round(x['live'][top]/3600,2),live_h_nearest3=round(x['live']['3']/3600,2),level1=len(x['level1'][top]),level1_nearest3=len(x['level1']['3'])))
    for k in x['level1']:
        for l in x['level1'][k]:
            FA.append(dict(network=x['place'],case=x['case'],day=x['day'],nearest=int(k),all_stations=k==top,issued_utc=str(U(l['now']))[:19],start_utc=str(U(l['t0']))[:19],lat=l['lat'],lon=l['lon'],r90_km=l['r90_km'],log_force=l['log_force'],index=l['index'],n_lp=l['n_lp'],n_hf=l['n_hf'],withdrawn=l['cancelled'] is not None,quake_M55=listed(l['now'],*n['centre'],5.5),quake_M45=listed(l['now'],*n['centre'],4.5)))
D=pd.DataFrame(D); FA=pd.DataFrame(FA,columns=['network','case','day','nearest','all_stations','issued_utc','start_utc','lat','lon','r90_km','log_force','index','n_lp','n_hf','withdrawn','quake_M55','quake_M45'])
def rate(k,T): lo,hi=pois(k,T); return dict(k=int(k),years=T,per_year=k/T,lo=lo,hi=hi)
Y=365.25*86400; J['quiet']={}
def T(k): return sum(x['live'][str(min(k,max(map(int,x['live']))))] for x in Q)/Y
def F(k): 
    f=FA[(FA.nearest==k)|(FA.all_stations&(FA.nearest<k))]; return f
for k in range(3,9):
    f=F(k); J['quiet'][k]=dict(raw=rate(len(f),T(k)),after_M55=rate(f.quake_M55.isna().sum(),T(k)),after_M45=rate(f.quake_M45.isna().sum(),T(k)),withdrawn=int(f.withdrawn.sum()))
a=FA[FA.all_stations]; J['quiet_a']=dict(days=len(Q),live_days=float(D.live_h.sum()/24),networks=int(D.network.nunique()),station_days=int(D.stations_with_data.sum()),level1=len(a),days_with_level1=int(a.groupby(['network','day']).ngroups),networks_with_level1=int(a.network.nunique()),per_network=a.network.value_counts().to_dict(),with_M45=int(a.quake_M45.notna().sum()),months=pd.to_datetime(D.day).dt.month.value_counts().sort_index().to_dict(),years=[D.day.min(),D.day.max()])
r=np.random.default_rng(1); nets=D.network.unique(); lv=D.groupby('network').live_h.sum()/24/365.25; ct=a.network.value_counts().reindex(nets).fillna(0); bs=[(ct[s].sum()/lv[s].sum()) for s in (r.choice(nets,len(nets)) for _ in range(4000))]; J['quiet_a']['by_network_resampling']=[float(np.percentile(bs,2.5)),float(np.percentile(bs,97.5))]
# ---- earthquakes
if os.path.exists('netalarm/quake_runs.csv'):
    q=pd.read_csv('netalarm/quake_runs.csv'); J['quakes']=dict(records=359,at_networks=len(q),usable=int((q.usable>=3).sum())); q=q[q.usable>=3]
    q['a_raised']=q.a_raised.astype(bool); q['b_raised']=q.b_raised.astype(bool); q['bin']=pd.cut(q.km,[0,300,1000,3000,21000],labels=['<300','300-1000','1000-3000','>3000'])
    J['quakes'].update(different=int(q.id.nunique()),all_a=share(q,'a_raised'),all_b=share(q,'b_raised'),a_by_km={b:share(d,'a_raised') for b,d in q.groupby('bin',observed=True)},a_by_mag={b:share(d,'a_raised') for b,d in q.groupby(pd.cut(q.mag,[4.4,5.4999,7.1],labels=['<5.5','>=5.5']),observed=True)},a_withdrawn=int((q.a_cancelled==True).sum()))
if __name__=='__main__' and not PARTIAL:
    keep=['case','place','time_utc','time_error_s','lat','lon','volume_Mm3','set','usable','stations','km','nearest_km','third_km','centre','a_caught','a_caught_strict','a_delay_s','a_error_km','a_r90_km','a_cancelled','a_struck_by','a_cause','a_note','b_caught','b_delay_s','b_error_km','b_cause','b_note','n3','n4','n5','n6','n7','n8','shifts_caught_of_10','quake_same_time']
    o=c[keep].copy(); o['main_result']=o.case.isin(main.case); o.to_csv('netalarm/netalarm_cases.csv',index=False); D.to_csv('netalarm/netalarm_quiet.csv',index=False); FA.to_csv('netalarm/false_level1.csv',index=False); json.dump(J,open('netalarm/rates.json','w'),indent=1,default=str)
