# T4 blind search for the largest family of look-alike small quakes in a 9 h window of one station.
import numpy as np, obspy, io
from scipy.signal import butter,sosfiltfilt,oaconvolve
FS=25
def prep(src,band):
    st=obspy.read(src); st.merge(fill_value=0); t=st[0]; x=t.data.astype(float); x-=np.median(x)
    fs=round(t.stats.sampling_rate); k=fs//FS
    x=sosfiltfilt(butter(4,band,'bandpass',fs=fs,output='sos'),x)[::k]
    return x/6.36672e8*1e9          # nm/s
def picks(x,sta=1.0,lta=60,thr=2.5,nmax=1200,sep=12):
    e=x*x; c=np.cumsum(np.r_[0,e]); s,l=int(sta*FS),int(lta*FS)
    S=(c[s:]-c[:-s])/s; m=len(S); L=np.full(m,np.inf); i=np.arange(l,m); L[i]=(c[i]-c[i-l])/l
    r=np.sqrt(S/L); out=[]; r2=r.copy()
    from scipy.signal import find_peaks
    p,_=find_peaks(r2,height=thr,distance=sep*FS); p=p[np.argsort(-r2[p])][:nmax]; return np.sort(p),r
def family(x,p,pre=4,post=18,lag=1.5,cc=0.6):
    n=int((pre+post)*FS); g=int(lag*FS); p=p[(p>pre*FS+g)&(p<len(x)-post*FS-g)]
    if len(p)<3: return None
    W=np.array([x[i-pre*FS:i+post*FS] for i in p]); W-=W.mean(1,keepdims=True); W/=np.linalg.norm(W,axis=1,keepdims=True)+1e-12
    N=1024; F=np.fft.rfft(W,N); K=len(p); best=np.zeros((K,K),'f4'); lagm=np.zeros((K,K),'i2')
    for i in range(K):
        c=np.fft.irfft(F*np.conj(F[i]),N); c=np.concatenate([c[:,-g:],c[:,:g+1]],1); j=c.argmax(1); best[i]=c[np.arange(K),j]; lagm[i]=j-g
    nb=(best>=cc).sum(1); i=nb.argmax(); m=np.flatnonzero(best[i]>=cc)
    stack=np.mean([x[p[j]+lagm[i,j]-pre*FS:p[j]+lagm[i,j]+post*FS]/np.linalg.norm(W[j]*1) /np.std(x[p[j]-pre*FS:p[j]+post*FS]) for j in m],0)
    return dict(nb=int(nb[i])-1,center=p[i],members=p[m],stack=stack,cc=best[i,m],nbmax=nb)
def match(x,s):
    s=s-s.mean(); s=s/np.linalg.norm(s); n=len(s)
    c=np.cumsum(np.r_[0,x]); c2=np.cumsum(np.r_[0,x*x]); v=(c2[n:]-c2[:-n])-(c[n:]-c[:-n])**2/n
    return oaconvolve(x,s[::-1],'valid')/np.sqrt(np.maximum(v,1e-9))
def count(cc,thr,sep=10):
    from scipy.signal import find_peaks
    p,_=find_peaks(cc,height=thr,distance=sep*FS); return p

BAND=[1,8]; THR=2.0; CC=0.5; H=0.35; ITER=2      # frozen settings, tuned on the target night only
def restack(x,p,s):
    n=len(s); W=np.array([x[i:i+n] for i in p]); W=W-W.mean(1,keepdims=True); return (W/np.linalg.norm(W,axis=1,keepdims=True)).mean(0)
def blind(x,iters=ITER):
    """largest family found blind: returns stack, match times (s), number of matches, same for the time-reversed stack (chance level)"""
    p,_=picks(x,thr=THR); f=family(x,p,cc=CC)
    if f is None: return None
    s=f['stack']
    for _ in range(iters):
        q=count(match(x,s),0.4)
        if len(q)<2: break
        s=restack(x,q,s)
    m=count(match(x,s),H); r=count(match(x,s[::-1]),H)
    return dict(stack=s,t=m/FS,n=len(m),rev=len(r),npick=len(p),seed=f['nb']+1)
