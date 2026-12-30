"""Fetch vertical-component data day by day, causal band-pass 1-9 Hz, resample to 20 sps, store float16.
Nothing is plotted or summarised here except completeness. usage: fetch.py JOB [JOB ...]"""
import sys, io, os, time, warnings, requests, numpy as np, pandas as pd, obspy
from scipy.signal import butter, sosfilt, resample_poly
from fractions import Fraction
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings('ignore')
DC={'E':'https://service.earthscope.org','G':'https://geofon.gfz.de','S':'https://eida.ethz.ch'}
OUT='./work/runup/wf'; FS=20
# name: dc, net, sta, loc, cha, [(start,end),...]
def yrs(t,n=3): # n control blocks of 365 d; block k ends 365*k d before failure day
    t=pd.Timestamp(t).normalize(); return [(t-pd.Timedelta(days=365*(k+1)),t-pd.Timedelta(days=365*k)) for k in range(1,n+1)]
def case(t,pre=45): t=pd.Timestamp(t).normalize(); return [(t-pd.Timedelta(days=pre),t+pd.Timedelta(days=1))]
J={
'O20K':('E','TA','O20K','--','BHZ',[('2017-07-01','2018-07-01'),('2016-04-22','2016-05-23'),('2019-05-21','2019-06-22')]),
'KNK':('E','AK','KNK','--','BHZ',[('2022-01-01','2023-01-01')]),
'EVN':('E','IO','EVN','--','BHZ',[('2018-01-01','2019-01-01')]),
'MMK':('S','CH','MMK','--','BHZ',[('2022-01-01','2023-01-01')]),
'KKN':('E','NK','KKN','--','BHZ',case('2026-08-26')+[('2026-08-27','2026-10-11')]+yrs('2026-08-26')),
'NUUG':('E','DK','NUUG','--','HHZ',case('2017-06-17')+yrs('2017-06-17')),
'R32K':('E','AK','R32K','--','BHZ',case('2025-08-10')+yrs('2025-08-10')),
'S32K':('E','AK','S32K','--','BHZ',case('2025-08-10')+yrs('2025-08-10')),
'LAUCH':('S','CH','LAUCH','--','HHZ',case('2025-05-28')+yrs('2025-05-28')),
'VDL':('S','CH','VDL','--','HHZ',case('2017-08-23')+yrs('2017-08-23')),
}
def day(a):
    name,d=a; dc,n,s,l,c,_=J[name]; fn=f'{OUT}/{name}/{d:%Y%m%d}.npy'
    if os.path.exists(fn) or os.path.exists(fn+'.none'): return
    st=None; e=''
    for k in range(5):
        try:
            r=requests.get(DC[dc]+'/fdsnws/dataselect/1/query',params=dict(net=n,sta=s,loc=l,cha=c,starttime=(d-pd.Timedelta('120s')).isoformat(),endtime=(d+pd.Timedelta('1D')).isoformat()),timeout=120)
            if r.status_code in(204,404): e='none';break
            if r.status_code==200 and len(r.content)>500: st=obspy.read(io.BytesIO(r.content)); break
            e=f'http{r.status_code}'
        except Exception as ex: e=type(ex).__name__
        time.sleep(3*2**k)
    if st is None:
        open(fn+('.none' if e=='none' else '.fail'),'w').write(e); return
    out=np.full(86400*FS,np.nan,np.float32); 
    try: st.merge(method=1)
    except Exception:
        sr=max(set(t.stats.sampling_rate for t in st),key=[t.stats.sampling_rate for t in st].count)
        st=obspy.Stream([t for t in st if t.stats.sampling_rate==sr]).merge(method=1)
    for t in st.split():
        sr=round(t.stats.sampling_rate,3)
        if t.stats.npts<60*sr: continue
        x=t.data.astype(float); x-=x[:int(10*sr)].mean()
        hi=min(9.0,0.45*sr); y=sosfilt(butter(4,[1.0,hi],'band',fs=sr,output='sos'),x); y[:int(20*sr)]=np.nan if 0 else 0
        f=Fraction(FS/sr).limit_denominator(200)
        if f!=1: y=resample_poly(y,f.numerator,f.denominator)
        y[:20*FS]=np.nan
        i0=int(round((t.stats.starttime.timestamp-d.timestamp())*FS))
        a0=max(0,i0); b0=min(len(out),i0+len(y))
        if b0>a0: out[a0:b0]=y[a0-i0:b0-i0]
    g=np.isfinite(out)
    if g.sum()<600*FS: open(fn+'.none','w').write('short'); return
    m=np.median(np.abs(out[g])); m=m if m>0 else 1.0
    out=np.clip(out/m*50,-65000,65000).astype(np.float16)
    np.save(fn+'.tmp.npy',out); os.replace(fn+'.tmp.npy',fn); open(fn+'.sc','w').write(repr(m))
if __name__=='__main__':
    for name in sys.argv[1:]:
        os.makedirs(f'{OUT}/{name}',exist_ok=True)
        D=[]
        for a,b in J[name][5]: D+=list(pd.date_range(a,b,freq='D',inclusive='left'))
        D=sorted(set(D)); t=time.time()
        with ThreadPoolExecutor(5) as ex: list(ex.map(day,[(name,d) for d in D]))
        ok=sum(os.path.exists(f'{OUT}/{name}/{d:%Y%m%d}.npy') for d in D)
        nf=sum(os.path.exists(f'{OUT}/{name}/{d:%Y%m%d}.npy.fail') for d in D)
        print(name,'days wanted',len(D),'have',ok,'failed requests',nf,f'{time.time()-t:.0f}s',flush=True)
