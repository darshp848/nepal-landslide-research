# T1 detector. Causal, 1 step per second. Import: from t1_detector import *
import numpy as np, os, csv
from scipy.ndimage import maximum_filter1d
def cmax(x,n):  # max of the past n samples
    return maximum_filter1d(x,n,origin=(n-1)//2,mode='constant',cval=0)
def csum(x,n):
    c=np.cumsum(np.r_[0.,x]); y=c[n:]-c[:-n]; return np.r_[np.full(n-1,np.nan),y]
def noise(q,good,step=30,a=3900,b=300):
    q=np.where(good,q,np.nan); out=np.full(len(q),np.nan)
    for i in range(a,len(q),step):
        w=q[i-a:i-b]; w=w[~np.isnan(w)]
        if len(w)>=(a-b)/2: out[i:i+step]=np.median(w)
    return out
def features(lp,hf,good,t0=0.):
    lp,hf=np.asarray(lp,float),np.asarray(hf,float); good=np.asarray(good,bool)
    L=cmax(lp,60); H=cmax(np.sqrt(np.maximum(np.nan_to_num(csum(hf,5)),0)/5),120)
    ok=csum(good.astype(float),300)>=299.5             # no gap in the past 5 min
    g=ok; nL,nH=noise(L,g),noise(H,g)
    return dict(t0=float(t0),L=L,H=H,nL=nL,nH=nH,ok=ok&(np.nan_to_num(nL)>1e-9)&(np.nan_to_num(nH)>1e-11))   # noise floor of 0 means a dead channel, not a quiet one
def quantities(fn):
    if not os.path.exists(fn): return None
    try: z=np.load(fn)
    except Exception: return None
    if 'none' in z.files: return None
    return features(z['lp'],z['hf'],z['good'],z['t0'])
def combine(k,e):
    """e None: Kakani alone"""
    n=len(k['L']) if e is None else min(len(k['L']),len(e['L'])); q={'t0':k['t0'],'LK':k['L'][:n],'HK':k['H'][:n]}
    with np.errstate(all='ignore'):
        q['sLK']=q['LK']/k['nL'][:n]; q['sHK']=q['HK']/k['nH'][:n]; q['R']=np.log10(q['LK']/q['HK'])
        q['sLE']=np.full(n,np.inf) if e is None else e['L'][:n]/e['nL'][:n]
    q['okK']=k['ok'][:n]; q['ok']=q['okK'] if e is None else q['okK']&e['ok'][:n]; return q
def load(F,key,both=True):
    k=quantities(f'{F}/{key}_KKN.npz'); e=quantities(f'{F}/{key}_EVN.npz') if both else None
    if k is None or (both and e is None): return None
    return combine(k,e)
def alarms(q,a,b,c,d,hold=1800,start=4500):
    with np.errstate(all='ignore'):
        f=(q['sLK']>=a)&(q['sLE']>=a)&(q['sHK']>=b)&(q['R']>=c)&(q['R']<=d)&q['ok']
    f[:start]=False; out=[];last=-10**9
    for i in np.flatnonzero(f):
        if i-last>=hold: out.append(i); last=i
    return out
