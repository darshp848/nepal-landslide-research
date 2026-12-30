# netalarm library: feeds open records to the unchanged software. Run from results/. Needs env CS_WORKDIR.
import os,sys,json,io,time,threading,warnings,concurrent.futures as cf,numpy as np,pandas as pd,obspy
warnings.filterwarnings('ignore'); sys.dont_write_bytecode=True
sys.path[:0]=['notquake/scripts','netalarm/software']
import nq_fetch as NF
from nq_fetch import U,km,response,record,order,DC
from valleyalarm.config import Network,Station,load_rule,rule_for
from valleyalarm.features import StationFeatures
from valleyalarm.replay import fast_run,set_arrival
from valleyalarm.simulate import experiments as XP
from valleyalarm.geo import dist_km
from scipy.stats import beta,chi2
RULE=load_rule(); assert RULE.sha256.startswith('95ac1e84c1ac97556b7abdc8ec841e895a3472378f07cede79c047787c90d6c2')
NC=os.environ['CS_WORKDIR']+'/.cache/nq'; C=os.environ['CS_WORKDIR']+'/.cache/na'; os.makedirs(C,exist_ok=True)
def code(s): return f"{s['net']}.{s['sta']}.{s['loc']}.{s['cha']}"
def feats(s,a,b,t):
    """software features of one channel, or None (no data / not broadband), or 'fail' (server)"""
    ok,g,_=response(s,t)
    if not ok: return None
    st=record(s,a,b)
    if st is None: return 'fail'
    f=None
    for tr in sorted(st,key=lambda q:q.stats.starttime):
        if tr.stats.sampling_rate<20 or tr.stats.npts<2: continue
        if f is None: f=StationFeatures(tr.stats.sampling_rate,RULE.features)
        if abs(tr.stats.sampling_rate-f.fs)>1e-3: continue
        f.push(tr.stats.starttime.timestamp,np.asarray(tr.data,float)/g)
    if f is None or len(f)<=900: return None
    set_arrival(f,XP.PACKET_S,XP.LATENCY_S); return f
def ok_at(f,t):
    i=int(t-f.t0); return bool(0<=i<len(f) and f.col('ok')[i])
def shift(lat,lon,seed):
    r=np.random.default_rng(seed); return lat+r.uniform(-.4,.4),lon+r.uniform(-.8,.8)
def network(name,centre,stations):
    return Network(str(name),True,tuple(centre),200,[Station(code(s),s['lat'],s['lon'],1.0) for s in stations])
def run(name,centre,stations,F,t0,t1):
    net=network(name,centre,stations); return fast_run(net,rule_for(net,RULE),{code(s):F[code(s)] for s in stations},t0,t1,simulated=False).recorder.rows
def level1(rows):
    gone={r['incident']:r['now'] for r in rows if r['action']=='CANCEL'}
    return [dict(now=float(r['now']),t0=float(r['t0']),cancelled=gone.get(r['incident']),**{k:r['position'][k] for k in ('lat','lon','r90_km','log_force','index','n_lp','n_hf')}) for r in rows if r['action']=='LEVEL1']
def live(F,t0,t1,n=3):
    """seconds in t0..t1 with at least n stations ok"""
    c=np.zeros(int(t1-t0),int)
    for f in F.values():
        i=int(f.t0-t0); o=f.col('ok'); a,b=max(0,i),min(len(c),i+len(o))
        if b>a: c[a:b]+=o[a-i:b-i]
    return int((c>=n).sum()),float(c.mean())
def cp(k,n,a=.05): return (0. if k==0 else float(beta.ppf(a/2,k,n-k+1)), 1. if k==n else float(beta.ppf(1-a/2,k+1,n-k)))
def pois(k,T,a=.05): return (0. if k==0 else chi2.ppf(a/2,2*k)/2/T, chi2.ppf(1-a/2,2*k+2)/2/T)
Z=[0,5,10,20,30,40,50,60,70,80,90,100,120,180]; TT=[0,1.3,2.4,4.6,6.2,7.6,8.9,10.1,11.2,12.2,13.0,13.8,18.9,20.2]
def ptime(deg): return 60*np.interp(deg,Z,TT)
