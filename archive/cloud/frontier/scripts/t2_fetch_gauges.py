# Open USGS gauge heights for the silence test. Needs env CS_WORKDIR (cache folder).
import os,re,io,random,math,time,requests,numpy as np,pandas as pd,concurrent.futures as cf
W=os.environ['CS_WORKDIR']; C=W+'/.cache/fr/usgs'; os.makedirs(C,exist_ok=True)
S=requests.Session(); S.headers['Accept-Encoding']='gzip'
def get(u,p):
    for k in range(5):
        try:
            r=S.get(u,params=p,timeout=300)
            if r.status_code==200: return r.text
            if r.status_code==404: return ''
        except Exception as e: pass
        time.sleep(5*2**k)
    return ''
boxes={'NC':(-84.4,35.0,-81.0,36.6),'TN':(-84.6,35.0,-81.6,36.7),'TX':(-100.6,29.4,-97.6,31.2),'CO':(-108.5,37.0,-104.9,40.9),'WA':(-122.3,45.7,-119.9,49.0)}
def rdb(t):
    L=[l for l in t.splitlines() if not l.startswith('#')]
    if len(L)<3: return pd.DataFrame()
    return pd.read_csv(io.StringIO('\n'.join([L[0]]+L[2:])),sep='\t',dtype=str)
pairs=[]
for st,b in boxes.items():
    d=rdb(get('https://waterservices.usgs.gov/nwis/site/',dict(format='rdb',bBox=','.join(map(str,b)),siteType='ST',hasDataTypeCd='iv',parameterCd='00065',siteStatus='active',siteOutput='expanded')))
    if len(d)==0: print(st,'none'); continue
    d=d[d.agency_cd=='USGS'].copy()
    d['riv']=d.station_nm.str.upper().str.split(r'\s+(?:AT|NEAR|NR|BELOW|BLW|BL|ABOVE|ABV|AB|IN|ON|@)\s+|,',regex=True).str[0].str.strip()
    d['da']=pd.to_numeric(d.drain_area_va,errors='coerce'); d['la']=pd.to_numeric(d.dec_lat_va); d['lo']=pd.to_numeric(d.dec_long_va)
    n=0
    for r,g in d.dropna(subset=['da']).groupby('riv'):
        g=g.sort_values('da')
        for a,c in zip(g.itertuples(),g.iloc[1:].itertuples()):
            km=math.hypot((a.la-c.la)*111.2,(a.lo-c.lo)*111.3*math.cos(math.radians(a.la)))
            if 3<=km<=60 and c.da<8*a.da: pairs.append((st,r,a.site_no,c.site_no,round(km,1),a.da,c.da)); n+=1
    print(st,len(d),'sites',n,'pairs',flush=True)
P=pd.DataFrame(pairs,columns=['state','river','up','down','km','da_up','da_down'])
random.seed(20261226)
P=pd.concat([g.sample(min(len(g),14),random_state=1) for _,g in P.groupby('state')]).reset_index(drop=True)
P.to_csv(C+'/pairs.csv',index=False); sites=sorted(set(P.up)|set(P.down)); print(len(P),'pairs',len(sites),'sites',flush=True)
wins=[('2022-01-01','2022-08-31'),('2022-09-01','2023-04-30'),('2023-05-01','2023-12-31'),('2024-01-01','2024-08-31'),('2024-09-24','2024-10-02'),('2025-07-02','2025-07-07')]
def job(a):
    s,(b,e)=a; fn=f'{C}/{s}_{b}.npy'
    if os.path.exists(fn): return
    t=get('https://waterservices.usgs.gov/nwis/iv/',dict(format='rdb',sites=s,parameterCd='00065',startDT=b+'T00:00Z',endDT=e+'T23:59Z'))
    d=rdb(t)
    if len(d)==0: np.save(fn,np.array([])); return
    c=[x for x in d.columns if x.endswith('_00065')]
    if not c: np.save(fn,np.array([])); return
    v=pd.to_numeric(d[c[0]],errors='coerce')
    tz=d.tz_cd.map({'EST':5,'EDT':4,'CST':6,'CDT':5,'MST':7,'MDT':6,'PST':8,'PDT':7,'UTC':0}).fillna(0)
    tt=pd.to_datetime(d.datetime)+pd.to_timedelta(tz,unit='h')
    k=v.notna(); np.save(fn,np.c_[(tt[k]-pd.Timestamp('2000-01-01')).dt.total_seconds()/60,v[k]])
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(job,[(s,w) for w in wins for s in sites]))
print('fetched',len(os.listdir(C)),flush=True)