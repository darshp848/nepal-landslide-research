"""Daily rain, mean temperature and strongest gust near each river from NOAA GHCN-Daily (open bulk bucket noaa-ghcn-pds). Labels causes only.
usage: python 06_weather.py rivers.csv CACHE OUT.csv"""
import sys,os,io,time,requests,numpy as np,pandas as pd
riv,C,OUT=sys.argv[1:4]; B='https://noaa-ghcn-pds.s3.amazonaws.com/'; os.makedirs(C+'/ghcn',exist_ok=True); S=requests.Session()
def get(k):
    f=C+'/ghcn/'+k.replace('/','_')
    if not os.path.exists(f):
        r=S.get(B+k,timeout=120); time.sleep(.3)
        if r.status_code!=200:
            if r.status_code in(403,404): return None      # S3 answers so when a station file is absent
            raise SystemExit(f'{r.status_code}: stopped')
        open(f,'wb').write(r.content)
    return f
inv=pd.read_fwf(get('ghcnd-inventory.txt'),colspecs=[(0,11),(12,20),(21,30),(31,35),(36,40),(41,45)],names=['id','lat','lon','el','y0','y1'])
inv=inv[(inv.y0<=2023)&(inv.y1>=2026)&inv.id.str.startswith(('US','CA'))]
rv=pd.read_csv(riv); out=[]; days=pd.date_range('2023-09-30','2026-10-04')
def series(la,lo,els,n,maxkm):
    x=inv[inv.el.isin(els)].copy(); x['km']=np.hypot((x.lat-la)*111.2,(x.lon-lo)*111.2*np.cos(np.radians(la))); x=x[x.km<maxkm].sort_values('km').drop_duplicates('id'); got=[]
    for i in x.id[:12]:
        f=get(f'csv/by_station/{i}.csv')
        if f is None: continue
        d=pd.read_csv(f,usecols=['DATE','ELEMENT','DATA_VALUE','Q_FLAG'],dtype={'DATE':str,'Q_FLAG':str}); d=d[d.ELEMENT.isin(els)&d.Q_FLAG.isna()&(d.DATE>='20230930')]
        d['DATE']=pd.to_datetime(d.DATE); p=d.pivot_table(index='DATE',columns='ELEMENT',values='DATA_VALUE').reindex(days)
        s=(p[els].mean(axis=1,skipna=False) if els==['TMAX','TMIN'] and set(els)<=set(p) else p.max(axis=1) if els!=['TMAX','TMIN'] else None)
        if s is None or s.notna().mean()<.6: continue
        got.append(s/10)
        if len(got)>=n: break
    return pd.concat(got,axis=1) if got else pd.DataFrame(index=days,columns=[0],dtype=float)
for r in rv.itertuples():
    la,lo=(r.up_lat+r.dn_lat)/2,(r.up_lon+r.dn_lon)/2
    p=series(la,lo,['PRCP'],3,60).max(axis=1); t=series(la,lo,['TMAX','TMIN'],1,60).bfill(axis=1).iloc[:,0]; g=series(la,lo,['WSF5','WSFG','WSF2'],1,150).bfill(axis=1).iloc[:,0]*3.6
    out.append(pd.DataFrame(dict(river_id=r.river_id,day=days,rain_mm=p.values,tmean_c=t.values,gust_kmh=g.values)))
d=pd.concat(out); d.to_csv(OUT,index=False); print(d.isna().groupby(d.river_id).mean()[['rain_mm','tmean_c','gust_kmh']].describe().round(2)); print(((d.rain_mm>=20)|(d.gust_kmh>=60)).mean(),(d.tmean_c<-2).mean())
