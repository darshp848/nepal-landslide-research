"""Routes, sliding motion, push on the ground, ground motion at stations, and the matching rule."""
import warnings; warnings.filterwarnings("ignore")
import sys,os,glob,numpy as np; sys.path.insert(0,"./work/work_flownet/scripts"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from numba import njit,prange
from scipy.signal import butter,sosfilt
from scipy.ndimage import uniform_filter1d
W="./work/work_bends"; FN="./work/work_flownet/cache"
STA={"KKN":(85.279,27.80),"EVN":(86.811651,27.95865),"SHL":(91.855949,25.566816)}
SENS={"KKN":636672000.,"EVN":1.82e9,"SHL":467279000.}
RHO=2200.; NT=420; PRE=20                 # seismograms run from PRE s before the start of the slide, 1 sample/s
SOS=butter(2,[1/80.,1/12.],"band",fs=1,output="sos")
@njit
def _run(s,sl,cs,mu,xih,dt,nmax):
    """Speed and place along the smoothed way: gravity, sliding friction, Voellmy drag. Returns place every dt."""
    o=np.empty(nmax); v=0.0; x=0.0; n=s.size; ds=s[1]-s[0]; moved=False; k=0
    for k in range(nmax):
        o[k]=x; i=int(x/ds)
        if i>=n-2: o[k:]=x; return o,k
        a=9.81*(sl[i]-mu[i]*cs[i])-9.81*v*v/xih
        v=v+a*dt
        if v<=0:
            v=0.0
            if moved: o[k:]=x; return o,k
        if v>1: moved=True
        x+=v*dt
    return o,nmax-1
def way(g,cell,V,lmax=25000.):
    """Smoothed centre line of a route: positions every 10 m (x east, y north, z up)."""
    from fn_core import path,mono
    P=path(g.down,int(cell)); w=g.w; x=(P%w)*30.0; y=-(P//w)*30.0; st=np.hypot(np.diff(x),np.diff(y)); d=np.concatenate([[0],np.cumsum(st)]); k=np.searchsorted(d,lmax)+1; P,x,y,d=P[:k],x[:k],y[:k],d[:k]
    z=mono(g.z.ravel()[P].astype(np.float64)); s=np.arange(0,d[-1],10.0); L=max(300.,1.5*V**(1/3)); m=max(3,int(L/10)|1)
    r=np.column_stack([np.interp(s,d,q) for q in (x,y,z)]);
    for j in range(3):
        a=r[:,j]; pad=np.concatenate([2*a[0]-a[m:0:-1],a,2*a[-1]-a[-2:-m-2:-1]]); r[:,j]=uniform_filter1d(uniform_filter1d(pad,m),max(3,m//2))[m:m+a.size]   # odd reflection keeps the end slopes
    return P,r
def force(r,V,pn,pf,lxi,rel,DT=.25):
    """Push on the ground (N, east north up) each second, for a mass V that lets go over rel seconds."""
    dr=np.diff(r,axis=0); h=np.hypot(dr[:,0],dr[:,1]); l=np.maximum(np.sqrt((dr**2).sum(1)),1e-3); s=np.concatenate([[0],np.cumsum(l)]); u=np.arange(0,s[-1],10.0); q=np.column_stack([np.interp(u,s,r[:,j]) for j in range(3)])
    d=np.gradient(q,10.0,axis=0); sl=-d[:,2]; cs=np.sqrt(np.maximum(1-np.clip(sl,-1,1)**2,0)); hd=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(q[:,:2],axis=0).T))])
    w=np.clip((hd-2000)/1000,0,1); mu=np.tan(np.radians(pn))*(1-w)+np.tan(np.radians(pf))*w
    n=int(NT/DT); xih=10**lxi*0.08*V**(1/3); x,k=_run(u,sl,cs,mu,xih,DT,n); p=np.column_stack([np.interp(x,u,q[:,j]) for j in range(3)])
    b=max(1,int(rel/DT)); a=np.zeros((n,3)); a[1:-1]=(p[2:]-2*p[1:-1]+p[:-2])/DT**2
    c=np.cumsum(np.vstack([np.zeros((b,3)),a]),0); a=(c[b:]-c[:-b])/b                       # parts let go one after the other
    a=np.apply_along_axis(lambda z:np.convolve(z,np.ones(8)/8,"same"),0,a); m=int(1/DT)
    return -RHO*V*a[::m][:NT],x[::m][:NT],np.gradient(x[::m][:NT])
def paz(name):
    from obspy import read_inventory
    I=read_inventory(f"{W}/data/resp_{name}.xml"); ch=[c for c in I[0][0] if c.code[-1]=="Z"][0]; p=ch.response.get_paz(); f=np.fft.rfftfreq(2048,1.0); s=2j*np.pi*f; s[0]=1e-9
    H=np.ones(f.size,complex)
    for z in p.zeros: H*=(s-z)
    for q in p.poles: H/=(s-q)
    k=np.argmin(abs(f-0.1)); return H/abs(H[k])
class Quake:
    """Ground motion from a push, by station and crust model."""
    def __init__(s,extra=None):
        z=np.load(W+"/cache/gf.npz"); s.D=z["D"]; s.G={k:np.fft.rfft(z[k],2048,axis=2) for k in z.files if k!="D"}; s.sta=dict(STA); s.H={k:paz(k) for k in STA}
        if extra:
            for k,p in extra.items(): s.sta[k]=p; s.H[k]=s.H["KKN"]
    def seis(s,F,lon,lat,names,model="template"):
        """Filtered instrument-velocity seismograms (m/s) for each station: up, north, east; from PRE s before the start."""
        from obspy.geodetics import gps2dist_azimuth
        f=np.zeros((F.shape[0]+PRE,3)); f[PRE:]=F/1e12; Ff=np.fft.rfft(f,2048,axis=0).T; om=2j*np.pi*np.fft.rfftfreq(2048,1.0); out=[]
        for n in names:
            d,az,_=gps2dist_azimuth(lat,lon,s.sta[n][1],s.sta[n][0]); d/=1000; a=np.radians(az); j=int(np.clip(np.searchsorted(s.D,d),1,s.D.size-1)); w=(d-s.D[j-1])/(s.D[j]-s.D[j-1]); G=s.G[model]; g=(1-w)*G[j-1]+w*G[j]
            r=np.sin(a)*Ff[0]+np.cos(a)*Ff[1]; t=np.cos(a)*Ff[0]-np.sin(a)*Ff[1]
            z=g[0]*Ff[2]+g[2]*r; R=g[1]*Ff[2]+g[3]*r; T=g[4]*t; N=R*np.cos(a)-T*np.sin(a); E=R*np.sin(a)+T*np.cos(a)
            for q in (z,N,E): out.append(np.fft.irfft(q*om*s.H[n],2048)[:F.shape[0]+PRE])
        return sosfilt(SOS,np.array(out),axis=1)
class Noise:
    """Real one-hour records on ordinary days, filtered like the signals. Components: up, north, east."""
    def __init__(s,names=("KKN","EVN","SHL")):
        s.h={}
        for n in names:
            for f in glob.glob(f"{W}/data/noise/{n}_*.npz"):
                z=np.load(f); q={c[-1]:c for c in z.files if len(c)==3}
                if n=="KKN": ok="Z" in q and "N" in q
                else: ok=all(c in q for c in "ZNE")
                if not ok: continue
                x=np.zeros((3,3590));
                for i,c in enumerate("ZNE"):
                    if c in q and z[q[c]].std()>0: x[i]=sosfilt(SOS,z[q[c]].astype(float)/SENS[n])
                s.h.setdefault(n,{})[int(f[-7:-4])]=x
        s.common=sorted(set.intersection(*[set(v) for v in s.h.values()])); s.kkn=sorted(s.h["KKN"])
    def draw(s,rng,names,need=NT+PRE+320):
        """The same real hour at every station (KKN's flat east channel is replaced by its north channel from another hour)."""
        h=int(rng.choice(s.common)); k=int(rng.integers(300,3590-need)); o=[]; pre=[]
        for n in names:
            real=n in s.h; hh=h if real else int(rng.choice(s.kkn)); x=s.h[n if real else "KKN"][hh].copy(); kk=k if real else int(rng.integers(300,3590-need))
            if x[2].std()==0: x[2]=s.h["KKN"][int(rng.choice(s.kkn))][1]
            o.append(x[:,kk+300:kk+300+NT+PRE]); pre.append(x[:,kk:kk+300].std(1))
        return np.vstack(o),np.concatenate(pre)
@njit(parallel=True,fastmath=True)
def match(d,sig,S,times,shifts,pre):
    """d: components x time (record, slide start expected at index pre). S: versions x components x time.
    Returns misfit share [version, shift, time] and size factor."""
    nv,nc,nt=S.shape; nT=times.size; nS=shifts.size; mis=np.empty((nv,nT),np.float32); amp=np.empty((nv,nT),np.float32); sh=np.empty((nv,nT),np.int32)
    w=np.empty((nc,nT)); D=np.zeros(nT)
    for q in range(nT):
        e=pre+times[q]
        for c in range(nc):
            a=0.0
            for i in range(e): a+=d[c,i]*d[c,i]
            w[c,q]=1.0/(sig[c]**2+0.09*max(a/e-sig[c]**2,0.0)); D[q]+=w[c,q]*a
    for v in prange(nv):
        best=np.full(nT,1e30)
        for k in range(nS):
            s0=shifts[k]; xy=np.zeros(nT); yy=np.zeros(nT)
            for c in range(nc):
                a=0.0; b=0.0; q=0; lo=max(0,s0)
                for i in range(lo,pre+times[nT-1]):
                    j=i-s0
                    if j>=nt: break
                    y=S[v,c,j]; a+=d[c,i]*y; b+=y*y
                    while q<nT and i==pre+times[q]-1:
                        xy[q]+=w[c,q]*a; yy[q]+=w[c,q]*b; q+=1
            for q in range(nT):
                A=xy[q]/yy[q] if yy[q]>0 else 0.0
                m=(D[q]-xy[q]*A)/D[q] if A>0 else 1.0
                if m<best[q]: best[q]=m; mis[v,q]=m; amp[v,q]=max(A,0.0); sh[v,q]=s0
    return mis,amp,sh
TIMES=np.array([60,90,120,180,300]); SHIFTS=np.arange(-20,21,2)
VERS=[(f,z) for f in ((10,2.5,4.2),(13,4.0,3.7),(16,5.5,3.2)) for z in ((8e6,12),(3e7,25),(1.2e8,40))]
