# Fetches open waveforms and reduces them to 1-per-second causal features. Usage: python fetch_features.py CACHE_DIR
import sys,io,os,csv,time,random,threading,queue,warnings
import numpy as np, requests, obspy
from obspy import UTCDateTime as T
from scipy.signal import butter,sosfilt,sosfilt_zi
warnings.filterwarnings('ignore')
C=sys.argv[1]; F=C+'/f'
STA={'KKN':('NK','KKN','BHZ',6.36672e8),'EVN':('IO','EVN','BHZ',1.81222e9)}
HOST={'KKN':['https://service.iris.edu'],'EVN':['https://geofon.gfz.de','https://service.iris.edu']}
def get(sta,a,b):
    n,s,c,g=STA[sta]
    for h in HOST[sta]:
        for k in range(4):
            try:
                r=requests.get(f"{h}/fdsnws/dataselect/1/query",params=dict(net=n,sta=s,loc='*' if 'iris' in h else '',cha=c,starttime=str(a)[:19],endtime=str(b)[:19]),timeout=120)
                if r.status_code==200 and len(r.content)>500: return r.content
                if r.status_code in (204,404): break
            except Exception as e: pass
            time.sleep(3*2**k)
    return None
def feat(raw,sta,a,b):
    st=obspy.read(io.BytesIO(raw)); g=STA[sta][3]
    fs=round(st[0].stats.sampling_rate); st=[t for t in st if round(t.stats.sampling_rate)==fs]
    N=int((b-a)*fs); x=np.zeros(N); ok=np.zeros(N,bool)
    for t in st:
        i=int(round((t.stats.starttime-a)*fs)); d=t.data.astype(float)
        j0=max(0,-i); i=max(i,0); m=min(len(d)-j0,N-i)
        if m>0: x[i:i+m]=d[j0:j0+m]; ok[i:i+m]=True
    if ok.sum()<600*fs: return None
    med=np.median(x[ok][::50]); x=np.where(ok,x-med,0.)/g
    hf=sosfilt(butter(4,[1,5],'bandpass',fs=fs,output='sos'),x)
    n1=N//fs
    hfms=(hf[:n1*fs]**2).reshape(n1,fs).mean(1)
    # anti-alias causally, decimate to 5 per second, then long-period band
    y=sosfilt(butter(4,1.0,'lowpass',fs=fs,output='sos'),x)[::fs//5]
    lp=sosfilt(butter(3,[0.02,0.05],'bandpass',fs=5,output='sos'),y)
    m=len(lp)//5; lpk=np.abs(lp[:m*5]).reshape(m,5).max(1)[:n1]
    good=ok[:n1*fs].reshape(n1,fs).all(1)
    return lpk.astype('f4'),hfms.astype('f4'),good
def work(q):
    while True:
        try: key,sta,a,b=q.get_nowait()
        except queue.Empty: return
        fn=f'{F}/{key}_{sta}.npz'
        if os.path.exists(fn): continue
        raw=get(sta,a,b)
        try: r=feat(raw,sta,a,b) if raw else None
        except Exception as e: r=None; print('bad',key,sta,str(e)[:80],flush=True)
        if r is None: np.savez_compressed(fn,none=1)
        else: np.savez_compressed(fn,lp=r[0],hf=r[1],good=r[2],t0=a.timestamp)
jobs=[]
for l in csv.DictReader(open(C+'/jobs.csv')): jobs.append((l['key'],T(l['a']),T(l['b'])))
qs={s:queue.Queue() for s in STA}
for k,a,b in jobs:
    for s in STA: qs[s].put((k,s,a,b))
th=[threading.Thread(target=work,args=(qs['KKN'],)) for _ in range(5)]+[threading.Thread(target=work,args=(qs['EVN'],)) for _ in range(5)]
[t.start() for t in th]
while any(t.is_alive() for t in th):
    time.sleep(60); print(time.strftime('%H:%M:%S'),{s:qs[s].qsize() for s in qs},flush=True)
print('DONE',flush=True)
