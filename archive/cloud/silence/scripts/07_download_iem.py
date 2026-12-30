"""Iowa Environmental Mesonet river reports for the storm days: one request at a time, one state and day each, stops at the first refusal.
No time of receipt here. usage: python 07_download_iem.py storms.csv OUTDIR"""
import sys,os,io,time,requests,pandas as pd,importlib.util
HERE=os.path.dirname(os.path.abspath(__file__)); sp=importlib.util.spec_from_file_location('f',HERE+'/05_floods.py'); F=importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
S=pd.read_csv(sys.argv[1]); O=sys.argv[2]; os.makedirs(O,exist_ok=True); drops=0
for s in S.itertuples():
    for day in pd.date_range(s.first_day,s.day_after_last)[:-1]:
        for st in F.STATES[s.storm].split():
            f=f'{O}/{day:%Y%m%d}_{st}.csv.gz'
            if os.path.exists(f): continue
            u='https://mesonet.agron.iastate.edu/cgi-bin/request/hads.py'; p=dict(stations='_ALL',network=st+'_DCP',sts=f'{day:%Y-%m-%d}T00:00Z',ets=f'{day+pd.Timedelta(days=1):%Y-%m-%d}T00:00Z',what='txt')
            t0=time.time()
            try: r=requests.get(u,params=p,timeout=300,headers={'User-Agent':'silence-research (python-requests; serial)'})
            except requests.RequestException as e:
                drops+=1; print('NET',day,st,repr(e)[:150],flush=True)
                if drops>=5: raise SystemExit('five dropped lines: stopped')
                time.sleep(20); continue
            if r.status_code!=200: raise SystemExit(f'REFUSED {r.status_code} {day} {st} {r.text[:200]!r}: stopped')
            try: d=pd.read_csv(io.StringIO(r.text),low_memory=False)
            except Exception as e: print('EMPTY',day,st,r.text[:100]); continue
            hg=[c for c in d.columns if c.startswith('HG') and not c.startswith('HGIF')]; hg=sorted(hg,key=lambda c:(not c.startswith('HGIRG'),not c.startswith('HGIR'),c))
            if not hg: print('NOSTAGE',day,st); continue
            v=d[hg].apply(pd.to_numeric,errors='coerce').bfill(axis=1).iloc[:,0]; o=pd.DataFrame(dict(id=d.station,obs=d.utc_valid,ft=v)).dropna(); o.to_csv(f,index=False)
            print(f'{day:%Y-%m-%d} {st} {len(r.content)/1e6:.1f} MB {time.time()-t0:.0f} s gauges {o.id.nunique()}',flush=True); time.sleep(max(1.5,0.3*(time.time()-t0)))
print('END')
