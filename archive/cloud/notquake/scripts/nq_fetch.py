# Fetch open records, check the station by its metadata, make features with the frozen nq_features.feat. Needs env CS_WORKDIR.
import os,io,sys,json,time,threading,warnings,hashlib,numpy as np,requests,obspy
from obspy import UTCDateTime as U
warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from nq_features import feat
from nq_stations import DC,km,near
C=os.environ['CS_WORKDIR']+'/.cache/nq'; F=C+'/f'; os.makedirs(F,exist_ok=True); os.makedirs(C+'/resp',exist_ok=True)
SEM={d:threading.Semaphore(6) for d in DC}; TL=threading.local()
def get(dc,svc,p,timeout=120,tries=3):
    if not hasattr(TL,'s'): TL.s=requests.Session(); TL.s.headers['User-Agent']='notquake research, polite, 6 parallel'
    for i in range(tries):
        try:
            with SEM[dc]: r=TL.s.get(f'{DC[dc]}/fdsnws/{svc}/1/query',params=p,timeout=timeout)
            if r.status_code==200: return r.content
            if r.status_code in (204,401,403,404,400,413): return b''
        except Exception: pass
        time.sleep(2*3**i)
    return None
def response(s,t):
    """(ok, gain at 1 Hz, ratio 0.02 Hz / 1 Hz) by metadata, epoch that holds time t"""
    k=f"{s['net']}_{s['sta']}_{s['loc']}_{s['cha']}"; fn=f'{C}/resp/{k}_{U(t).strftime("%Y%m%d")}.json'
    if os.path.exists(fn): return json.load(open(fn))
    b=get(s['dc'],'station',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],starttime=str(U(t)-7200)[:19],endtime=str(U(t)+3600)[:19],level='response'))
    out=[False,0,0]
    if b is None: return out
    try:
        inv=obspy.read_inventory(io.BytesIO(b)); r=inv[0][0][0].response
        a=np.abs(r.get_evalresp_response_for_frequencies([0.02,1.0],output='VEL')); out=[bool(a[1]>0 and a[0]>=0.7*a[1]),float(a[1]),float(a[0]/a[1])]
    except Exception:
        try:   # poles and zeros only
            pz=r.get_paz(); g=lambda f:abs(np.prod([2j*np.pi*f-z for z in pz.zeros])/np.prod([2j*np.pi*f-p for p in pz.poles])); q=g(0.02)/g(1.0)
            out=[bool(q>=0.7 and r.instrument_sensitivity.value>0),float(r.instrument_sensitivity.value),float(q)]
        except Exception: pass
    json.dump(out,open(fn,'w')); return out
def record(s,a,b):
    d=get(s['dc'],'dataselect',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],starttime=str(U(a))[:23],endtime=str(U(b))[:23]),timeout=240)
    if d is None: return None
    if len(d)<512: return obspy.Stream()
    try: return obspy.read(io.BytesIO(d))
    except Exception: return obspy.Stream()
def features(s,a,b,t=None):
    """dict or None; cached. t: time for the metadata epoch"""
    a,b=U(a),U(b); k=f"{s['net']}_{s['sta']}_{s['loc']}_{s['cha']}_{s['dc']}_{a.strftime('%Y%m%dT%H%M%S')}_{int(b-a)}"; fn=f'{F}/{k}.npz'
    if os.path.exists(fn):
        z=np.load(fn); return None if 'none' in z.files else {x:z[x] for x in z.files}
    ok,g,q=response(s,t or a+4500)
    if not ok: return None
    st=record(s,a,b)
    if st is None: return None                       # server failure: not cached
    try: f=feat(st,g,a,b) if len(st) else None
    except Exception: f=None
    if f is None: np.savez(fn,none=1); return None
    np.savez_compressed(fn,**f); return f
def gaps_ok(f,i,after=180):
    """the detector's own gap rule at second i, and no gap to i+after"""
    g=f['good']; return bool(g[i-300:i+after].all() and g[i-3900:i-300].sum()>=1800)
def alive(f):
    """the detector's own ok flag at the origin second: also false for a dead channel (noise floor of zero)"""
    import t1_detector as T; return bool(T.features(f['lp'],f['hf'],f['good'],float(f['t0']))['ok'][4500])
def order(stations):
    """sites, nearest first; each site is the list of its copies: BH before HH, then location code, then data centre"""
    G={}
    for s in stations: G.setdefault((s['sta'],round(s['km']/2)),[]).append(s)
    return [sorted(g,key=lambda s:(s['cha'][0]!='B',s['loc'],s['net'],list(DC).index(s['dc']))) for g in sorted(G.values(),key=lambda g:min(x['km'] for x in g))]
def pick(stations,t,max_try=60):
    """near and second station with their features around time t; choice by distance and gaps only. The first copy of a site that is usable is taken."""
    t=U(t); a,b=t-4500,t+1800; near1=sec=None; log=[]
    for g in order(stations)[:max_try]:
        if near1 is not None and km(g[0]['lat'],g[0]['lon'],near1[0]['lat'],near1[0]['lon'])<10: continue
        for s in g:
            f=features(s,a,b,t); good=f is not None and gaps_ok(f,4500) and alive(f)
            if good: break
        log.append(f"{s['net']}.{s['sta']}:{s['km']:.0f}:{'ok' if good else 'no'}")
        if good:
            if near1 is None: near1=(s,f)
            else: sec=(s,f); break
    return near1,sec,log
