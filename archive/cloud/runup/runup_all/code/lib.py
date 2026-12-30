import os, ctypes, numpy as np, pandas as pd
from scipy.signal import butter, sosfilt
FS=20; HR=3600*FS; WF='./work/runup/wf'
lib=ctypes.CDLL('./work/runup/code/libdet.so'); P=ctypes.c_void_p
lib.detect.restype=ctypes.c_long; lib.detect.argtypes=[P,P,ctypes.c_long,ctypes.c_float,ctypes.c_long,P,P,P,P]
SOS=butter(4,[2,8],'band',fs=FS,output='sos')
def load(name,a,b,end=None):
    """amplitudes in counts (daily scale undone); returns x (NaN gaps), t0"""
    D=pd.date_range(a,b,freq='D',inclusive='left'); x=np.full(len(D)*86400*FS,np.nan,np.float32)
    for i,d in enumerate(D):
        f=f'{WF}/{name}/{d:%Y%m%d}.npy'
        if os.path.exists(f): x[i*86400*FS:(i+1)*86400*FS]=np.load(f).astype(np.float32)*(float(open(f+'.sc').read().replace('np.float32(','').strip(')'))/50)
    if end is not None: x=x[:int((pd.Timestamp(end)-D[0]).total_seconds()*FS)]
    return x,D[0]
def filt(x):
    """in place, to save memory"""
    bad=~np.isfinite(x); x[bad]=0; zi=np.zeros((SOS.shape[0],2)); n=5_000_000
    for i in range(0,len(x),n): o,zi=sosfilt(SOS,x[i:i+n].astype(float),zi=zi); x[i:i+n]=o
    return x,bad
def detect(y,bad,ton):
    m=int(len(y)/HR*600)+1000
    idx=np.zeros(m,np.int64);r=np.zeros(m,np.float32);a=np.zeros(m,np.float32);nm=np.zeros((m,16),np.int32)
    b=bad.astype(np.uint8); n=lib.detect(y.ctypes.data,b.ctypes.data,len(y),ton,m,idx.ctypes.data,r.ctypes.data,a.ctypes.data,nm.ctypes.data)
    return dict(i=idx[:n].copy(),r=r[:n].copy(),a=a[:n].copy(),nm=nm[:n].reshape(n,4,4).copy())
def shaking(y,bad,step=600):
    """median |y| in each 10 min bin -> trailing-hour medians evaluated every 10 min (time = end of hour)"""
    k=step*FS; n=len(y)//k; Y=np.abs(y[:n*k:5]).reshape(n,-1); B=bad[:n*k:5].reshape(n,-1).mean(1)
    med=np.median(Y,1); med[B>0.1]=np.nan
    return med
def trailmax(t,v,D):
    """max of v over (t-D, t-6h], causal; -inf if none"""
    out=np.full(len(t),-np.inf); from collections import deque; q=deque(); j=0
    for i in range(len(t)):
        while j<len(t) and t[j]<=t[i]-6*HR:
            while q and v[q[-1]]<=v[j]: q.pop()
            q.append(j); j+=1
        while q and t[q[0]]<=t[i]-D: q.popleft()
        if q: out[i]=v[q[0]]
    return out
def dedupe(t,hold=24*HR):
    out=[];last=-10**15
    for u in t:
        if u-last>=hold: out.append(u); last=u
    return np.array(out,np.int64)
_TM={}
def _tm(t,v,D,key):
    if key is None: return trailmax(t,v,D)
    if key not in _TM: _TM[key]=trailmax(t,v,D)
    return _TM[key]
def rule(t,N,Nmin,K,D,fac=1.0,key=None):
    """t: decision times; N[:,0..3] counts in 0-1,1-2,2-3,3-4 h. rising K hours, last count>=Nmin, and above fac x the largest in previous D"""
    ok=(N[:,0]>=Nmin)&(N[:,K-1]>=1)
    for k in range(K-1): ok&=N[:,k]>N[:,k+1]
    if D>0: ok&=N[:,0]>fac*_tm(t,N[:,0].astype(float),D*24*HR,None if key is None else key+(D,))
    return t[ok]
def simalerts(e,th,Nmin,K,D):  # decision when event window is complete (10 s after trigger)
    return dedupe(rule(e['i']+200,e['nm'][:,th],Nmin,K,D))
def plaincounts(e):
    t=e['i']; s=lambda h: np.searchsorted(t,t-h*HR,'left'); i=np.arange(len(t)); c=[i-s(1),s(1)-s(2),s(2)-s(3),s(3)-s(4)]
    return np.stack(c,1)
def cntalerts(e,Nmin,K,D): return dedupe(rule(e['i']+200,plaincounts(e),Nmin,K,D))
def shkalerts(med,X,K,D):
    s=pd.Series(med); h=s.rolling(6,min_periods=5).median().values; n=len(h)
    H=np.stack([np.r_[np.full(6*k,np.nan),h[:n-6*k]] for k in range(4)],1); t=(np.arange(n)+1)*600*FS
    base=s.rolling(7*144,min_periods=144).median().values
    ok=H[:,0]>=X*base
    for k in range(K-1): ok&=H[:,k]>H[:,k+1]
    if D>0:
        mx=pd.Series(h).shift(36).rolling(D*144-36,min_periods=1).max().values; ok&=~(H[:,0]<=mx)
    return dedupe(t[np.nan_to_num(ok).astype(bool)])
def success(al,tf): # tf sample; alert issued 1-24 h before
    d=(tf-al)/HR; return bool(((d>=1)&(d<=24)).any())
def coverage(al,bad):
    """share of random failure times (data present) that would count as warned"""
    n=len(bad); m=np.zeros(n//FS+90000,bool)
    for a in al: s=a//FS; m[s+3600:s+86401]=1
    return m[:n//FS]
