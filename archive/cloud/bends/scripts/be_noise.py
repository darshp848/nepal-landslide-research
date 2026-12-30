"""Download real ground noise of the open stations on ordinary days of August-October 2026, reduced to 1 sample/s.
The event days (25-27 August and 10 October onward) are never requested here."""
import io,os,sys,time,numpy as np,requests,json,warnings; warnings.filterwarnings("ignore")
from concurrent.futures import ThreadPoolExecutor
from obspy import read,UTCDateTime as U,read_inventory
from scipy.signal import firwin,lfilter
W="./work/work_bends"; UA={"User-Agent":"bends-research-study/1.0 (non-commercial hazard study)"}
ST=[("NK","KKN","BH?"),("IO","EVN","BH?"),("IN","SHL","HH?"),("NQ","KNSET","HN?"),("NQ","KTNP2","HN?")]
rng=np.random.default_rng(2026); t0=U("2026-08-01"); t1=U("2026-10-09T22:00:00"); H=[]
while len(H)<90:
    t=t0+float(rng.uniform(0,t1-t0)); t=U(t.year,t.month,t.day,t.hour)
    if U("2026-08-25")<=t<=U("2026-08-28") or t in H: continue
    H.append(t)
def get(u,p,n=4):
    for k in range(n):
        try:
            r=requests.get(u,params=p,timeout=90,headers=UA)
            if r.status_code in(200,204,404): return r
        except Exception: pass
        time.sleep(2*2**k)
    return None
inv={}
for n,s,c in ST:
    r=get("https://service.iris.edu/fdsnws/station/1/query",dict(net=n,sta=s,cha=c,level="response",starttime="2026-08-01",endtime="2026-10-20")); open(f"{W}/data/resp_{s}.xml","wb").write(r.content)
    I=read_inventory(io.BytesIO(r.content))
    for ch in I[0][0]: print(s,ch.code,ch.start_date,ch.sample_rate,ch.azimuth,ch.dip,ch.response.instrument_sensitivity.value,ch.response.instrument_sensitivity.input_units,ch.sensor.description if ch.sensor else "",flush=True)
def one(a):
    j,(n,s,c),t=a; f=f"{W}/data/noise/{s}_{j:03d}.npz"
    if os.path.exists(f): return s,1
    r=get("https://service.iris.edu/fdsnws/dataselect/1/query",dict(net=n,sta=s,cha=c,starttime=str(t)[:19],endtime=str(t+3600)[:19]))
    if r is None or r.status_code!=200: return s,0
    try:
        st=read(io.BytesIO(r.content)); o={}
        for ch in sorted({x.stats.channel for x in st}):
            q=st.select(channel=ch).copy(); q.merge(method=1,fill_value=None); x=q[0]
            if np.ma.is_masked(x.data) or x.stats.npts<3590*x.stats.sampling_rate: continue
            fs=x.stats.sampling_rate; d=x.data.astype(float); m=d.mean(); d-=m; k=int(round(fs)); h=firwin(8*k+1,.4,fs=fs); d=np.convolve(d,h,"same")[::k]; o[ch]=d[:3590].astype(np.float32); o["mean_"+ch]=m
        np.savez(f,t=str(t),**o); return s,int(len(o)>0)
    except Exception as e: print("bad",s,j,repr(e)[:80],flush=True); return s,0
os.makedirs(W+"/data/noise",exist_ok=True)
J=[(j,x,t) for j,t in enumerate(H) for x in ST if x[0]!="NQ" or j<25]
with ThreadPoolExecutor(6) as ex:
    R=[]
    for k,r in enumerate(ex.map(one,J)):
        R.append(r)
        if k%40==0: print(k,len(J),flush=True)
print({s:[sum(v for q,v in R if q==s),sum(q==s for q,v in R)] for s in {q for q,v in R}}); print("DONE")
