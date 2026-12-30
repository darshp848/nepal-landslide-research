"""Download NOAA MADIS hourly river files, one connection, at most 2 files/s, and keep
only river-stage records with their time of receipt. Counts nothing.
Weeks are fetched in bit-reversed order, so stopping early still leaves an even spread over 3 years.
Any 403/429/5xx (except plain 404 = file absent) stops the job.  usage: python 01_download_madis.py OUTDIR STOP_UTC storms.csv
Storm windows come first, then the weeks."""
import sys,os,time,gzip,queue,threading,requests,netCDF4,numpy as np,pandas as pd
OUT,STOP=sys.argv[1],pd.Timestamp(sys.argv[2])
BASE='https://madis-data.ncep.noaa.gov/madisPublic1/data/archive/'
W0=pd.Timestamp('2023-10-01'); NW=157
order=[int(format(i,'08b')[::-1],2) for i in range(256)]; order=[w for w in order if w<NW]
q=queue.Queue(maxsize=40); log=open(OUT+'/log.txt','a')
def say(s): log.write(time.strftime('%H:%M:%S ')+s+'\n'); log.flush()
def parse(b):
    d=netCDF4.Dataset('x',memory=gzip.decompress(b)); d.set_auto_mask(True)
    f=lambda v:np.ma.filled(d[v][:].astype(float),np.nan)
    st=f('riverStage'); fl=f('riverFlow')
    sid=np.char.strip(netCDF4.chartostring(d['stationId'][:]).astype(str)); prov=np.char.strip(netCDF4.chartostring(d['dataProvider'][:]).astype(str))
    k=np.isin(prov,['HADS','AFWS'])
    return dict(id=sid[k].astype('S11'),prov=(prov[k]=='AFWS'),obs=f('observationTime')[k],rec=f('receivedTime')[k],stage=st[k].astype('f4'),lat=f('latitude')[k].astype('f4'),lon=f('longitude')[k].astype('f4'))
def work():
    while True:
        it=q.get()
        if it is None: return
        ts,b,lm=it
        try: np.savez_compressed(f"{OUT}/{ts:%Y%m%d_%H}.npz",lastmod=lm,**parse(b))
        except Exception as e: say(f'PARSE {ts} {e!r}')
th=threading.Thread(target=work); th.start(); S=requests.Session(); n=0; miss=0; bad=0
S.headers['User-Agent']='silence-research (python-requests; one connection, <=2 req/s)'
ev=pd.read_csv(sys.argv[3]); ev=[(r.storm,pd.date_range(r.first_day,r.day_after_last,freq='h')[:-1]) for r in ev.itertuples()]
blocks=ev+[(f'week {w}',pd.date_range(W0+pd.Timedelta(hours=w*168),periods=168,freq='h')) for w in order]
def run():
    global n,miss,bad
    for w,hh in blocks:
        for ts in hh:
            if pd.Timestamp.now('UTC').tz_localize(None)>STOP: say(f'stop time reached in {w} at {ts}'); return
            p=f"{OUT}/{ts:%Y%m%d_%H}"
            if os.path.exists(p+'.npz') or os.path.exists(p+'.missing'): continue
            t0=time.time()
            try: r=S.get(BASE+ts.strftime('%Y/%m/%d/LDAD/hydro/netCDF/%Y%m%d_%H%M.gz'),timeout=60)
            except requests.RequestException as e:
                bad+=1; say(f'NET {ts} {e!r}'[:300])
                if bad>=5: say('five network errors: stopped'); return
                time.sleep(20); continue
            if r.status_code==404: miss+=1; open(p+'.missing','w').close()
            elif r.status_code!=200: say(f'REFUSED {r.status_code} {ts}: stopped'); return
            else: q.put((ts,r.content,r.headers.get('Last-Modified',''))); n+=1
            time.sleep(max(0,0.5-(time.time()-t0)))
        say(f'{w} done n={n} missing={miss}')
run(); q.put(None); th.join(); say(f'END n={n} missing={miss} bad={bad}')
