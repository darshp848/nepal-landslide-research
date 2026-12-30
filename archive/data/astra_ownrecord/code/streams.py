import pandas as pd,numpy as np,re,json,zipfile
from core import *
records=pd.read_csv('records.csv')
idx=json.load(open('packet/series/index.json'))
events=pd.read_csv('events.csv')
ev={r.site:pd.Timestamp(r.date) for r in events.itertuples() if r.kind!='proxy'}
def series(i):
    return pd.read_csv('packet/series/'+idx[i]['id']+'.csv')
def daily(i):
    a=series(i);x=idx[i]
    if 'episode' in x['id']:start=pd.Timestamp(re.search(r'20\d\d-\d\d-\d\d',x['notes'])[0]+' 12:00')
    elif i<45:start=pd.Timestamp('2019-09-05 20:58')
    else:start=pd.Timestamp('2023-06-30 23:00')
    t=start+pd.to_timedelta(np.rint(a.t_days*1440),unit='m')
    return a.value.groupby(t.dt.normalize()).median().to_frame()
def inputs():
    out={};ends={}
    def add(s,k,x):
        x=x.sort_index()
        assert not x.index.duplicated().any()
        out.setdefault(s,{})[k]=x.asfreq('D')
        ends[s]=max(ends.get(s,x.index[-1]),x.index[-1])
    p=pd.read_csv('packet/preonzo_daily.csv',index_col=0,parse_dates=True)
    for k in p:add('Preonzo',k,p[[k]])
    for j,k in enumerate([1,3,6]):
        x=pd.concat([daily(i) for i in [*range(33+4*j,37+4*j),24+k]])
        add('Veslemannen',f'P{k}',x[x.index<ev['Veslemannen']])
    z=zipfile.ZipFile('open/gnss_data_raw.zip')
    for r in records[(records.use=='daily')&records.stream.str.contains('rtklib')].itertuples():
        d=pd.read_csv(z.open(r.stream))
        d.index=pd.to_datetime(d.time.str[:10])
        # Don't carry a lost point beyond its coverage or include the rockfall day.
        if r.id in ('LS11','GG02'):d=d[d.index<ev[r.site]]
        ids=d[['position','device_type','reference_label']]
        for j,b in d.groupby(ids.ne(ids.shift()).any(axis=1).cumsum()):
            x=(b[['e','n']]*1000).round(3)
            x.loc[~((b.sd_e.between(0,.010))&(b.sd_n.between(0,.010)))]=np.nan
            x=x.replace([np.inf,-np.inf],np.nan)
            add(r.site,r.id+'_'+str(j),x)
    return out,ends
def coarse():
    # The quarterly figure is rounded to common reporting dates, no interpolation.
    for i in [4,6,7,8,9]:
        x=series(i);step=30 if i==4 else 91
        v=x.value if i==4 else x.value.diff()/x.t_days.diff()
        dates=pd.Timestamp('1987-10-01')+pd.to_timedelta(x.t_days.round(),unit='d')
        ix=pd.DatetimeIndex((dates+pd.Timedelta(days=15)).dt.to_period('M').dt.to_timestamp())
        if i!=4:
            ix=pd.DatetimeIndex([(d+pd.Timedelta(days=45)).to_period('Q').start_time for d in dates])
        assert not ix.duplicated().any()
        yield step,idx[i]['id'].split('_bm')[1].split('_')[0],frame(ix,v.values,v.values,ix[0],step,0,0,True)
