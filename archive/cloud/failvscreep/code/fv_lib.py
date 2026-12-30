"""failvscreep processing. Same steps and thresholds as the insar track; pixel size, window and frames are per case; hot loops are in fast.c."""
import os,json,ctypes as ct,datetime as dt,numpy as np
from scipy.ndimage import gaussian_filter,label
F='./work/fvc/'; LAM=5.546576; K=-LAM/(4*np.pi); TP=2*np.pi; CCMIN=0.25; S8=np.ones((3,3))
so=ct.CDLL(os.path.dirname(os.path.abspath(__file__))+'/fast.so'); vp=lambda a:a.ctypes.data_as(ct.c_void_p); ci,cd=ct.c_int,ct.c_double
D=lambda e:dt.datetime.strptime(e,'%Y%m%d'); yr=lambda e:(D(e)-dt.datetime(2015,1,1)).days/365.25; days=lambda p:(D(p[9:])-D(p[:8])).days
def md(a): a=a[np.isfinite(a)]; return (np.median(a),1.4826*np.median(abs(a-np.median(a))),len(a)) if len(a) else (np.nan,np.nan,0)
def layshadow(z,S,inc,e,n):
    N=z.shape[0]; z=np.ascontiguousarray(z,'f4'); a=np.zeros((N,N),'u1'); b=a.copy(); so.layshadow(vp(z),ci(N),cd(S),cd(inc),cd(e),cd(n),vp(a),vp(b)); return a.astype(bool),b.astype(bool)
class Proc:
    def __init__(s,G,px_e,px_n,refmask=None):
        s.G=G; s.H,s.W=G['dem'].shape; s.pe,s.pn=px_e,px_n; s.P=s.H*s.W; ref=~G['glac'] if refmask is None else ~G['glac']&refmask; s.fit=np.ascontiguousarray(ref,'u1'); s.ref=~G['glac']; s.ctl=ref
        yy,xx=np.mgrid[0:s.H,0:s.W].astype('f8'); s.X=np.ascontiguousarray((xx-s.W/2)/s.W); s.Y=np.ascontiguousarray((yy-s.H/2)/s.H); s.h0=np.ascontiguousarray((np.nan_to_num(G['dem'])-3500)/1000.,'f8')
    def gf(s,a,k): return gaussian_filter(a.astype('f4'),(k*1000/s.pn,k*1000/s.pe),mode='constant',truncate=3)
    def local_fit(s,v,ok,k=1.5):
        w=ok.astype('f4'); v0=np.where(ok,v,0).astype('f4'); hm=np.nanmean(s.G['dem']) if s.G['dem'].size else 0; h0=((np.nan_to_num(s.G['dem'])-hm)/1000).astype('f4')
        S=[s.gf(x,k) for x in (w,w*h0,w*h0*h0,v0,v0*h0)]; den=S[0]*S[2]-S[1]**2
        with np.errstate(all='ignore'): b=(S[0]*S[4]-S[1]*S[3])/(den+0.01*S[0]**2); a=(S[3]-b*S[1])/S[0]; o=a+b*h0
        o[S[0]<0.02]=np.nan; return o
    def anomaly(s,v,ok): return v-s.local_fit(v,ok&s.ref)
    def prep(s,u,c,P):
        bt=np.array([days(p) for p in P]); k=(bt<=96)|((bt>=300)&(bt<=430)); P=[p for p,q in zip(P,k) if q]; 
        if not k.all(): u=u[k];c=c[k]
        np.nan_to_num(u,copy=False,nan=0,posinf=0,neginf=0); u[abs(u)>=150]=0; ok=((u!=0)&(c>=CCMIN*255)).view('u1'); n=len(P); s0=np.zeros(n);s1=np.zeros(n)
        so.hcorr(vp(u),vp(ok),vp(s.fit),vp(s.X),vp(s.Y),vp(s.h0),ci(n),ci(s.P),vp(s0),vp(s1)); good=np.isfinite(s1)&(s1<4)
        for i in range(n): m=ok[i].astype(bool)&(abs(u[i])<8*np.nan_to_num(s1[i],nan=1)+TP); ok[i]=m; u[i][~m]=0
        if good.all(): return u,c,ok,P,s1
        return u[good],c[good],ok[good],[p for p,g in zip(P,good) if g],s1[good]
    def loops(s,P):
        ix={p:i for i,p in enumerate(P)}; ad={}
        for p in P: ad.setdefault(p[:8],[]).append(p[9:])
        return np.array([(ix[f'{a}_{b}'],ix[f'{b}_{c}'],ix[f'{a}_{c}']) for a in ad for b in ad[a] for c in ad.get(b,[]) if f'{a}_{c}' in ix],'i4').reshape(-1,3)
    def loop_mask(s,u,ok,P):
        L=np.ascontiguousarray(s.loops(P)); ok=ok.copy(); f=ct.c_double(0)
        if len(L): so.loopmask(vp(u),vp(ok),vp(L),ci(len(L)),ci(len(P)),ci(s.P),ci(2),ct.byref(f))
        return ok,f.value,len(L)
    def stack(s,u,ok,cc,P,nboot,seed):
        q0=np.flatnonzero(ok.any(0).ravel()); dtv=np.array([yr(p[9:])-yr(p[:8]) for p in P],'f4'); eps=sorted({e for p in P for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}; I=np.array([[ie[p[:8]],ie[p[9:]]] for p in P])
        rng=np.random.default_rng(seed); M=[np.ones(len(P),'f4')]
        for _ in range(nboot): m=np.bincount(rng.integers(0,len(eps),len(eps)),minlength=len(eps)).astype('f4'); M.append(m[I[:,0]]*m[I[:,1]])
        M=np.stack(M); v=np.full(s.P,np.nan,'f4'); e=v.copy(); n=np.zeros(s.P,'i4'); uf=u.reshape(len(P),-1); kf=ok.reshape(len(P),-1); cf=cc.reshape(len(P),-1); A1=M*dtv; A2=M*dtv**2
        for k in range(0,len(q0),8000):
            q=q0[k:k+8000]; kk=kf[:,q].astype(bool); w=np.where(kk,(cf[:,q]/255.)**2,0).astype('f4'); num=A1@(w*np.where(kk,uf[:,q],0).astype('f4')); den=A2@w
            with np.errstate(all='ignore'): R=(K*num/den).astype('f4')
            v[q]=R[0]; n[q]=kk.sum(0)
            if nboot:
                B=R[1:]; B[~np.isfinite(B)]=np.nan
                with np.errstate(all='ignore'):
                    if np.isnan(B).any(): m=np.nanmedian(B,0); e[q]=1.4826*np.nanmedian(abs(B-m),0)
                    else: m=np.median(B,0); e[q]=1.4826*np.median(abs(B-m),0)
        r=lambda a:a.reshape(s.H,s.W); return r(v),r(e),r(n)
    def sbas(s,u,ok,cc,P,pix):
        eps=sorted({e for p in P for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}; t=np.array([yr(e) for e in eps]); I=np.ascontiguousarray([[ie[p[:8]],ie[p[9:]]] for p in P],'i4'); bw=int((I[:,1]-I[:,0]).max())
        pix=np.ascontiguousarray(pix,'i4'); vel=np.zeros(len(pix)); used=np.zeros(len(pix),'i4'); so.sbas(vp(u),vp(ok),vp(cc),vp(I),vp(t),ci(len(P)),ci(len(eps)),ci(s.P),cd(K),cd(0.02),vp(pix),ci(len(pix)),ci(bw),vp(vel),vp(used)); o=np.full(s.P,np.nan); o[pix]=vel; return o.reshape(s.H,s.W)
    def finish(s,v,e,n,nmin):
        g=np.isfinite(v)&(abs(v)<100)&np.isfinite(e)&(n>=nmin); a=np.where(g,s.anomaly(np.where(g,v,0),g),np.nan); c=g&s.ctl&(s.G['slope']>=20); x=md(a[c]); 
        if x[2]<50: x=md(a[g])
        return dict(a=a.astype('f4'),s=e.astype('f4'),good=g,sigc=x[1],n=n)
    def frame_maps(s,u,ok,cc,P,cut):
        """maps A, C, and the last-365-day / earlier rates, for pairs already limited to the cut-off"""
        b=np.array([days(p) for p in P]); second=np.array([D(p[9:]) for p in P]); out={}
        def sub(m): return (u,ok,cc,P) if m.all() else (u[m],ok[m],cc[m],[p for p,q in zip(P,m) if q])
        m=b<=96; U=sub(m); _,e,n=s.stack(*U,100,1); pix=np.flatnonzero(n.ravel()>=100); v=s.sbas(*U,pix) if len(pix) else np.full((s.H,s.W),np.nan); out['A']=s.finish(v,e,n,100); lm=second[m]>cut-dt.timedelta(365); del U
        for nm,q,nmin in (('L',m&(second>cut-dt.timedelta(365)),10),('E',m&~(second>cut-dt.timedelta(365)),30)):
            if q.sum()>=nmin: U=sub(q); out[nm]=s.finish(*s.stack(*U,30,3),nmin); del U
        q=b<=24
        if q.sum()>=30: out['C']=s.finish(*s.stack(*sub(q),100,2),30)
        return out
    def combine(s,M,geo,smin=0.3):
        """M: {frame: dict(a,s,good,sigc)}; geo: {frame: (clear,sens)} -> downslope rate, sigma, number of frames"""
        num=np.zeros((s.H,s.W));den=num.copy();k=num.copy()
        for f in M:
            cl,ss=geo[f]; g=M[f]['good']&cl&(abs(ss)>=smin)&np.isfinite(M[f]['a']); w=1/(M[f]['s']**2+M[f]['sigc']**2); num+=np.where(g,M[f]['a']*ss*w,0);den+=np.where(g,ss**2*w,0);k+=g
        with np.errstate(all='ignore'): return np.where(k>0,num/den,np.nan).astype('f4'),np.where(k>0,1/np.sqrt(den),np.nan).astype('f4'),k.astype('u1')
def flag(rA,sA,rC,sC,slope,sign=1,k=1.0):
    """frozen rule v1 (k=1): clusters of >=4 px per map, merged. k=0.75 is the labelled loosened variant."""
    m=np.zeros(rA.shape,bool); B0=slope>=20
    for r,s,rm,zm in ((rA,sA,2,4),(rC,sC,3,3)):
        with np.errstate(invalid='ignore',divide='ignore'): lab,n=label(B0&(r*sign>=rm*k)&(r*sign/s>=zm*k),S8)
        sz=np.bincount(lab.ravel()); sz[0]=0; m|=(sz>=4)[lab]
    return label(m,S8)
