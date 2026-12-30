"""Was the gauge really silent? A sample of silences in ordinary time is looked up in the National Water Model's gauge snapshots
(public Google bucket; USGS data by another route, frozen about 4 to 5 hours after the reading; discharge only).
usage: python 10_check_other_route.py COUNT_DIR rivers.csv OUT.csv N"""
import sys,time,urllib.parse,requests,netCDF4,numpy as np,pandas as pd
C,RV,O,N=sys.argv[1:5]; V=pd.read_csv(RV,dtype={'up_site':str,'dn_site':str}); site=dict(zip(V.up,V.up_site)); site.update(dict(zip(V.dn,V.dn_site)))
X=pd.read_csv(C+'/rings.csv',parse_dates=['alarm_utc','last_arrival_utc']); X=X[(~X.in_storm_window)&(~X.high_water)]; S=requests.Session(); out=[]
bc=X[X.rule=='b']; a=X[X.rule=='a']; pick=pd.concat([a.sample(min(int(N),len(a)),random_state=1),bc.sample(min(60,len(bc)),random_state=1)])
def look(t,cache={}):
    t=t.floor('15min')
    if t in cache: return cache[t]
    n=f'nwm.{t:%Y%m%d}/usgs_timeslices/{t:%Y-%m-%d_%H:%M}:00.15min.usgsTimeSlice.ncdf'; r=S.get('https://storage.googleapis.com/national-water-model/'+urllib.parse.quote(n),timeout=60); time.sleep(.2)
    if r.status_code==404: cache[t]=None; return None
    if r.status_code!=200: raise SystemExit(f'{r.status_code}: stopped')
    d=netCDF4.Dataset('x',memory=r.content); i=[x.strip() for x in netCDF4.chartostring(d['stationId'][:]).astype(str)]; q=np.ma.filled(d['discharge'][:].astype(float),np.nan); cache[t]={a for a,b in zip(i,q) if b>-900}; return cache[t]
for r in pick.itertuples():
    for g in r.gauges.split('+'):
        before=look(r.last_arrival_utc-pd.Timedelta('60min')); dur=look(r.last_arrival_utc+pd.Timedelta('45min')) ; s=site[g]
        res='no snapshot' if before is None or dur is None else 'not in the other source' if s not in before else 'other route had it' if s in dur else 'silent there too'
        out.append(dict(rule=r.rule,river_id=r.river_id,gauge=g,last_arrival_utc=r.last_arrival_utc,cause=r.cause,result=res))
d=pd.DataFrame(out); d.to_csv(O,index=False); print(d.groupby(['rule','result']).size().unstack(fill_value=0))
