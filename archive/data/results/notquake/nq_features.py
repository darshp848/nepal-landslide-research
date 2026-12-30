# Records to 1-per-second causal features. Same filters as the September-tuned code (scripts/fetch_features.py of track frontier); only the gain and rate now vary by station.
import io,numpy as np,obspy
from scipy.signal import butter,sosfilt
def feat(st,gain,a,b):
    """st obspy Stream of one vertical channel, gain counts per m/s, a..b UTCDateTime. returns slow peak, fast power, good flag, all per second"""
    fs=round(st[0].stats.sampling_rate); st=[t for t in st if round(t.stats.sampling_rate)==fs]
    if fs%5 or fs<20: return None
    N=int(round((b-a)*fs)); x=np.zeros(N); ok=np.zeros(N,bool)
    for t in st:
        i=int(round((t.stats.starttime-a)*fs)); d=np.ma.filled(t.data.astype(float),0.); j0=max(0,-i); i=max(i,0); m=min(len(d)-j0,N-i)
        if m>0: x[i:i+m]=d[j0:j0+m]; ok[i:i+m]=True
    if ok.sum()<600*fs: return None
    med=np.median(x[ok][::50]); raw=np.abs(np.where(ok,x,0)); x=np.where(ok,x-med,0.)/gain
    hf=sosfilt(butter(4,[1,5],'bandpass',fs=fs,output='sos'),x); n1=N//fs; hfms=(hf[:n1*fs]**2).reshape(n1,fs).mean(1)
    y=sosfilt(butter(4,1.0,'lowpass',fs=fs,output='sos'),x)[::fs//5]; lp=sosfilt(butter(3,[0.02,0.05],'bandpass',fs=5,output='sos'),y)
    m=len(lp)//5; lpk=np.abs(lp[:m*5]).reshape(m,5).max(1)[:n1]; good=ok[:n1*fs].reshape(n1,fs).all(1)
    return dict(lp=lpk.astype('f4'),hf=hfms.astype('f4'),good=good,raw=raw[:n1*fs].reshape(n1,fs).max(1).astype('f4'),t0=a.timestamp)
