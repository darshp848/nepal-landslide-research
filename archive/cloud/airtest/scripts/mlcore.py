"""mlscan core: load a LiCSAR window, plant motion, compute features, simple-method scores and object scoring.
Finds slopes that are MOVING. It says nothing about collapse. Units: cm, years, radians. Displacement + = towards the satellite; downslope + in all score maps."""
import os,json,glob,datetime as dt,numpy as np,numba as nb,cv2
from scipy import ndimage as ndi
LAM=5.546576; K4=4*np.pi/LAM; N=400
D=lambda s:dt.datetime.strptime(s,'%Y%m%d'); yr=lambda s:(D(s)-dt.datetime(2015,1,1)).days/365.25
def G(a,s): return cv2.GaussianBlur(a.astype('f4'),(0,0),s,borderType=cv2.BORDER_REFLECT)
class Region:
    """One window. w wrapped phase (rad), c coherence 0-1, u unwrapped phase."""
    def __init__(s,path,wc=None,want_u=True):
        g=np.load(path+'/geo.npz'); s.name=os.path.basename(path); s.bb=g['bb']; s.h=np.nan_to_num(g['h']).astype('f4')
        E,Nn,U=[np.nan_to_num(g[k]).astype('f4') for k in 'ENU']; s.lat=(s.bb[1]+s.bb[3])/2; s.px=np.cos(np.radians(s.lat))*111.32; s.py=110.9   # m per pixel
        fs=sorted(glob.glob(path+'/2*.npz')); s.pairs=[os.path.basename(f)[:17] for f in fs]; Z=[np.load(f) for f in fs]
        s.valid=np.stack([z['w']!=0 for z in Z]); s.w=np.stack([z['w'] for z in Z]).astype('f4')/9000; s.c=np.stack([z['c'] for z in Z]).astype('f4')/255
        s.u=np.stack([z['u'] for z in Z]).astype('f4') if want_u else None
        s.c[~s.valid]=0; s.t1=np.array([yr(p[:8]) for p in s.pairs],'f4'); s.t2=np.array([yr(p[9:]) for p in s.pairs],'f4'); s.dt=s.t2-s.t1
        hs=G(s.h,1.0); gy,gx=np.gradient(hs); gx=gx/s.px; gy=-gy/s.py; m=np.hypot(gx,gy)+1e-6                 # east, north gradient
        s.slope=np.degrees(np.arctan(m)); dz=-m; n=np.sqrt(1+m*m); s.dx=-gx/m/n; s.dy=-gy/m/n; s.dz=dz/n        # unit downslope vector
        s.sens=E*s.dx+Nn*s.dy+U*s.dz; s.sg=np.where(s.sens>=0,1,-1).astype('f4')
        s.cosli=(-gx*E-gy*Nn+U)/n; r=np.hypot(E,Nn)+1e-6; a=-(gx*E+gy*Nn)/r; inc=np.degrees(np.arccos(np.clip(U,-1,1))); al=np.degrees(np.arctan(a))
        s.layover=(al>inc); s.shadow=(-al>90-inc); s.inc=inc                                                 # al>0: slope faces the satellite
        s.hp=(s.h-G(s.h,15))/1000; s.curv=G(s.h,2)-G(s.h,5); s.rough=np.sqrt(np.maximum(G(s.h**2,1.5)-G(s.h,1.5)**2,0))
        s.has=(U!=0)&(s.h!=0)&(s.valid.mean(0)>.2)
        if wc is None and os.path.exists(path+'/wc.npz'): wc=np.load(path+'/wc.npz')
        s.tree=wc['tree'] if wc is not None else np.zeros((N,N)); ice=(wc['ice']+wc['water'])>.3 if wc is not None else np.zeros((N,N),bool)
        s.ice=ice; s.ok=s.has&~ice&(s.slope>=10); s.km2=s.ok.sum()*s.px*s.py/1e6
        s._u0=None
    def subset(s,keep):
        import copy; q=copy.copy(s); q.pairs=[p for p,k in zip(s.pairs,keep) if k]
        for a in ('valid','w','c','t1','t2','dt'): setattr(q,a,getattr(s,a)[keep])
        q.u=s.u[keep] if s.u is not None else None; q._u0=None; return q
    def month(s): return np.array([(D(p[:8])+(D(p[9:])-D(p[:8]))/2).month for p in s.pairs])
# ---------- planted motion ----------
def tfun(kind,t0,t1,rng,south):
    """Cumulative displacement (years-equivalent, average slope 1) on a daily grid."""
    t=np.arange(t0,t1+.01,1/365.25); L=t1-t0
    if kind=='steady': r=np.ones_like(t)
    elif kind=='summer': r=((np.mod(t-(0 if south else .5)+.17,1))<.34).astype(float)
    elif kind=='accel': r=np.exp((t-t1)/.35)+.05
    else: a=rng.uniform(t0+.1,t1-.3); r=((t>a)&(t<a+1/6)).astype(float)
    F=np.cumsum(r); return t,F/F[-1]*L
def plants(R,seed,n=45,sign=1,gap_km=3.5,rate=None,area=None,kind=None,place=None):
    rng=np.random.default_rng(seed); t0,t1=R.t1.min(),R.t2.max(); out=[]; used=np.zeros((N,N),bool)
    cand=np.argwhere(R.ok&(R.slope>=15)) if place is None else np.argwhere(place); yy,xx=np.mgrid[:N,:N]
    for _ in range(n*12):
        if len(out)>=n: break
        y,x=cand[rng.integers(len(cand))]
        if used[y,x] or min(y,x,N-1-y,N-1-x)<8: continue
        A=area or np.exp(rng.uniform(np.log(.04),np.log(3))); v=rate or np.exp(rng.uniform(np.log(2),np.log(150))); k=kind or rng.choice(['steady','summer','accel','burst'],p=[.4,.2,.2,.2])
        e=np.exp(rng.uniform(0,np.log(2.5))); a=np.sqrt(A/np.pi*e)*1000; b=np.sqrt(A/np.pi/e)*1000; q=int(3+2*a/R.px); Y=slice(max(0,y-q),min(N,y+q+1)); X=slice(max(0,x-q),min(N,x+q+1))
        ex=(xx[Y,X]-x)*R.px; ny=-(yy[Y,X]-y)*R.py; dh=np.hypot(R.dx[y,x],R.dy[y,x]); ux,uy=R.dx[y,x]/dh,R.dy[y,x]/dh
        rr=np.hypot((ex*ux+ny*uy)/a,(-ex*uy+ny*ux)/b); nz=G(rng.normal(size=rr.shape),1.5); nz=nz/(nz.std()+1e-6)*.12
        p=np.clip((1.12-rr-nz)/.24,0,1).astype('f4')                                   # flat top, tapered irregular edge
        if (p>.5).sum()<3: continue
        out.append(dict(Y=Y,X=X,p=p,rate=v*sign,area=float((p>.5).sum()*R.px*R.py/1e6),kind=str(k),y=int(y),x=int(x),t=tfun(k,t0,t1,rng,R.lat<0)))
        g=gap_km*1000+a; used|=((xx-x)*R.px)**2+((yy-y)*R.py)**2<g*g
    return out
def add(R,w,c,u,P,seed=0,reunwrap=False):
    """Add plants to wrapped phase w, coherence c, unwrapped u (copies returned)."""
    rng=np.random.default_rng(seed+9999); w=w.copy(); c=c.copy(); u=None if u is None else u.copy()
    for q in P:
        t,F=q['t']; dF=np.interp(R.t2,t,F)-np.interp(R.t1,t,F); f=-K4*R.sens[q['Y'],q['X']]*q['p']*q['rate']; ph=dF[:,None,None]*f[None]
        gy,gx=np.gradient(f) if min(f.shape)>1 else (f*0,f*0)
        gam=np.abs(np.sinc(dF[:,None,None]*gx/(2*np.pi))*np.sinc(dF[:,None,None]*gy/(2*np.pi))); c0=np.clip(c[:,q['Y'],q['X']],.02,.98); c1=c0*np.clip(gam,.02,1)
        sd=np.sqrt(np.maximum((1/c1**2-1)-(1/c0**2-1),0)/20); nz=np.clip(rng.normal(size=ph.shape)*sd,-np.pi,np.pi); c[:,q['Y'],q['X']]=np.where(c[:,q['Y'],q['X']]>0,c1,0)
        a=w[:,q['Y'],q['X']]; w[:,q['Y'],q['X']]=np.angle(np.exp(1j*(a+ph+nz))).astype('f4')
        if u is not None:
            a=u[:,q['Y'],q['X']]; new=np.where(a!=0,a+ph+nz,0)
            if reunwrap:                                          # sensitivity test: planted patch re-unwrapped with an ordinary 2-D unwrapper
                from skimage.restoration import unwrap_phase
                for k in np.flatnonzero(np.abs(ph).reshape(len(ph),-1).max(1)>1.5):
                    ok=a[k]!=0; bd=ok&(q['p']<=0)
                    if ok.sum()<9 or bd.sum()<3: continue
                    z=np.ma.masked_array(np.angle(np.exp(1j*new[k])),~ok); z=np.asarray(unwrap_phase(z,rng=0).filled(0)); new[k]=np.where(ok,z-2*np.pi*np.round(np.median((z-a[k])[bd])/(2*np.pi)),0)
            u[:,q['Y'],q['X']]=new
    return w,c,u
# ---------- wrapped-phase processing ----------
@nb.njit(parallel=True,fastmath=True,cache=True)
def _hfit(ang,wt,hp,bs):
    K=ang.shape[0]; o=np.zeros(K,'f4')
    for k in nb.prange(K):
        best=-1.;bb=0.
        for b in bs:
            r=0.;i=0.
            for j in range(ang.shape[1]):
                a=ang[k,j]-b*hp[j]; r+=wt[k,j]*np.cos(a); i+=wt[k,j]*np.sin(a)
            m=r*r+i*i
            if m>best: best=m;bb=b
        o[k]=bb
    return o
def reference(R,w,c):
    """Remove, without unwrapping, each pair's height-tied phase and local (1.5 km) mean phase. Returns residual phase, + = downslope-consistent, and weight."""
    K=len(w); wt=np.where(R.ok|(R.has&~R.ice),c**2,0).astype('f4'); s=(slice(None),slice(2,None,5),slice(2,None,5)); cs=np.cos(w);sn=np.sin(w)
    def ref(cs,sn):
        out=np.empty_like(w)
        for k in range(K): out[k]=np.arctan2(G(wt[k]*sn[k],15),G(wt[k]*cs[k],15))
        return out
    a0=ref(cs,sn); sub=(w[s]-a0[s]).reshape(K,-1); hp=R.hp[s[1:]].ravel(); b=_hfit(sub.astype('f4'),wt[s].reshape(K,-1),hp.astype('f4'),np.arange(-8,8.1,.5).astype('f4'))
    w1=w-b[:,None,None]*R.hp[None]; a1=ref(np.cos(w1),np.sin(w1)); r=w1-a1; r=np.arctan2(np.sin(r),np.cos(r))
    return (-r*R.sg[None]).astype('f4'),wt
VG=np.arange(-96,97,4).astype('f4')            # rad/yr of line-of-sight phase; +-42 cm/yr, the 12-day aliasing limit
@nb.njit(parallel=True,fastmath=True,cache=True)
def _stacks(f,w,dt,grp,ng,vg):
    K,H,W=f.shape; rate=np.zeros((ng,H,W),'f4'); se=np.full((ng,H,W),np.float32(1e3)); sw=np.zeros((ng,H,W),'f4'); disp=np.zeros((3,H,W),'f4'); cube=np.zeros((len(vg),H,W),'f4'); dv=vg[1]-vg[0]
    for y in nb.prange(H):
        cr=np.zeros(len(vg)); 
        for x in range(W):
            for g in range(ng):
                a=0.;b=0.;n=0.
                for k in range(K):
                    if grp[g,k]: q=w[k,y,x]; a+=q*f[k,y,x]*dt[k]; b+=q*dt[k]*dt[k]; n+=q
                sw[g,y,x]=n
                if b>1e-7:
                    r=a/b; e=0.
                    for k in range(K):
                        if grp[g,k]: q=w[k,y,x]; z=f[k,y,x]-r*dt[k]; e+=(q*dt[k]*z)**2
                    rate[g,y,x]=r; se[g,y,x]=np.sqrt(e)/b+1e-3
            a=0.;b=0.;n=1e-6;cr[:]=0.
            for k in range(K):
                q=w[k,y,x]
                if q<=0: continue
                p=f[k,y,x]; a+=q*p; b+=q*abs(p); n+=q
                th=p-vg[0]*dt[k]; c0=np.cos(th); s0=np.sin(th); cd=np.cos(dv*dt[k]); sd=np.sin(dv*dt[k])
                for j in range(len(vg)):
                    cr[j]+=q*c0; t=c0*cd+s0*sd; s0=s0*cd-c0*sd; c0=t
            disp[0,y,x]=a/(b+1e-6); disp[1,y,x]=b/n; disp[2,y,x]=n
            for j in range(len(vg)): cube[j,y,x]=cr[j]/n
    return rate,se,sw,disp,cube
def features(R,w,c,terrain=True):
    """Feature dict (name -> 400x400 float32)."""
    f,wt=reference(R,w,c); mo=R.month(); warm=np.isin(mo,[11,12,1,2,3,4] if R.lat<0 else [5,6,7,8,9,10]); sh=R.dt<=24.5/365.25; mid=(R.t1+R.t2)/2; q=np.clip(((mid-mid.min())/(np.ptp(mid)+1e-6)*8).astype(int),0,7)
    grp=np.array([sh,np.ones_like(sh),warm,~warm,q<4,q>=4]+[q==i for i in range(8)]); rate,se,sw,disp,cube=_stacks(f,wt,R.dt,grp,len(grp),VG); cm=1/K4; F={}
    t=rate/se; nm=['S','A','warm','cold','h1','h2']
    for i,n in enumerate(nm): F['r_'+n]=rate[i]*cm; F['t_'+n]=np.clip(t[i],-30,30)
    wS=sw[0]+1e-6
    for s in (1,2,4): F[f'r_S_g{s}']=G(rate[0]*cm*wS,s)/G(wS,s); F[f't_S_g{s}']=G(F['t_S'],s); F[f't_A_g{s}']=G(F['t_A'],s)
    tq=np.sort(np.stack([G(np.clip(t[6+i],-10,10),1) for i in range(8)]),0); F['tq_max']=tq[-1]; F['tq_2']=tq[-2]; F['tq_med']=tq[3:5].mean(0); F['tq_min']=tq[0]
    inn=G(F['r_S'],1.5); F['ring']=inn-(G(F['r_S'],7)*2-G(F['r_S'],4)); F['anis']=G(disp[0],1); F['absph']=disp[1]; F['absph_ctr']=G(disp[1],1)-G(disp[1],8); j0=len(VG)//2
    for s in (1,2.5):
        C=np.stack([G(a,s) for a in cube]); P=C[j0+1:].max(0); M=C[:j0].max(0); F[f'P0_{s}']=C[j0]; F[f'Pp_{s}']=P-C[j0]; F[f'Pm_{s}']=M-C[j0]; F[f'Pd_{s}']=P-M; F[f'vpk_{s}']=VG[C.argmax(0)]*cm
    gx=np.zeros((N,N),'f4'); gy=gx.copy(); sd=(R.dt[sh]**2).sum()
    for k in np.flatnonzero(sh):                                     # stacked phase gradient (after Fu et al. 2022), + sign folded back out
        a=f[k]*-R.sg; e=np.exp(1j*a); gx[:,1:-1]+=np.angle(e[:,2:]*np.conj(e[:,:-2]))[:,:]*R.dt[k]; gy[1:-1]+=np.angle(e[2:]*np.conj(e[:-2]))*R.dt[k]
    F['pgrad']=np.hypot(G(gx,1),G(gy,1))/sd*cm; F['pgrad_g3']=G(F['pgrad'],3)
    cS=c[sh].mean(0); cL=c[~sh].mean(0) if (~sh).any() else cS*0; F['cohS']=cS; F['cohL']=cL; F['coh_ctr']=G(cS,1)-G(cS,8); F['coh_ratio']=cL/(cS+.05); F['wsum']=disp[2]
    if terrain: F.update(terrain_feats(R))
    return {k:v.astype('f4') for k,v in F.items()}
TERR=['slope','sens','asens','cosli','inc','hp','curv','rough','laysha']
def terrain_feats(R): return dict(slope=R.slope,sens=R.sens,asens=abs(R.sens),cosli=R.cosli,inc=R.inc,hp=R.hp,curv=R.curv,rough=R.rough,laysha=(R.layover|R.shadow))
# ---------- simple methods ----------
def simple(R,F):
    v=abs(R.sens)>=.3; z=lambda a:np.where(v,a,-9e9).astype('f4')
    return dict(S1=z(F['r_S']/np.maximum(abs(R.sens),.3)),S1z=z(F['t_S']),S2=z(F['Pp_1']-np.maximum(F['Pm_1'],0)),S3=F['pgrad'])
def smooth_score(a,s):
    if s==0: return a
    m=(a>-1e8).astype('f4'); d=G(m,s); return np.where(m>0,G(np.where(m>0,a,0),s)/np.maximum(d,1e-3),-9e9).astype('f4')
# ---------- frozen rule (blind_rule.txt), adapted to one frame ----------
def rule_prepare(R):
    """Per pair: robust ramp + height fit removed; pixels in mostly broken loops nulled. Done once on the unplanted stack."""
    u=R.u.copy(); ok=(u!=0)&(R.c>=.25)&R.has[None]; fit=R.has&~R.ice; yy,xx=np.mgrid[:N,:N]; X=(xx-200)/200.; Y=(yy-200)/200.; h0=(R.h-np.median(R.h[fit]))/1000
    A=np.stack([np.ones_like(h0),X,Y,h0,h0**2],-1).reshape(-1,5).astype('f8')
    for i in range(len(u)):
        idx=np.flatnonzero((ok[i]&fit).ravel())
        if len(idx)<500: ok[i]=False; continue
        y=u[i].ravel()[idx].astype('f8'); B=A[idx]; w=np.ones(len(idx))
        for _ in range(4):
            Bw=B*w[:,None]; cf=np.linalg.solve(Bw.T@B+1e-6*np.eye(5),Bw.T@y); r=y-B@cf; sd=1.4826*np.median(abs(r-np.median(r)))+1e-3; w=1/(1+(r/(2*sd))**2)
        u[i]-=(A@cf).reshape(N,N).astype('f4')
    ix={p:i for i,p in enumerate(R.pairs)}; ad={}
    for p in R.pairs: ad.setdefault(p[:8],[]).append(p[9:])
    L=[(ix[f'{a}_{b}'],ix[f'{b}_{c}'],ix[f'{a}_{c}']) for a in ad for b in ad[a] for c in ad.get(b,[]) if f'{a}_{c}' in ix]
    nbad=np.zeros(u.shape,'u1'); na=nbad.copy()
    for a,b,c in L:
        m=ok[a]&ok[b]&ok[c]
        if m.sum()<200: continue
        q=u[a]+u[b]-u[c]; q=q-np.median(q[m]); bad=m&(abs(q)>np.pi/2)
        for k in (a,b,c): nbad[k]+=bad; na[k]+=m
    ok&=~((na>0)&(nbad>.5*na)); u[~ok]=0; R._u0=(u,ok,len(L)); return R._u0
def local_fit(R,v,ok,s=15.):
    w=ok.astype('f4'); v0=np.where(ok,v,0).astype('f4'); h0=(R.h-np.median(R.h[R.has]))/1000; S=[G(x,s) for x in (w,w*h0,w*h0*h0,v0,v0*h0)]; den=S[0]*S[2]-S[1]**2
    with np.errstate(all='ignore'): b=(S[0]*S[4]-S[1]*S[3])/(den+.01*S[0]**2); a=(S[3]-b*S[1])/S[0]; o=a+b*h0
    o[S[0]<.02]=np.nan; return o
def rule_score(R,sign=1,P=(),nboot=40,seed=0,reunwrap=False):
    """Joint score: >=1 where the frozen rule flags; lower values = all thresholds loosened together."""
    u,ok,_=R._u0 or rule_prepare(R); u=u*sign; c=R.c
    if len(P): _,c,u=add(R,np.zeros_like(u),R.c,np.where(ok,u,0),P,seed,reunwrap); ok=ok&(c>=.25)
    eps=sorted({e for p in R.pairs for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}; I=np.array([[ie[p[:8]],ie[p[9:]]] for p in R.pairs]); rng=np.random.default_rng(1); M=[np.ones(len(I),'f4')]
    for _ in range(nboot): m=np.bincount(rng.integers(0,len(eps),len(eps)),minlength=len(eps)).astype('f4'); M.append(m[I[:,0]]*m[I[:,1]])
    M=np.stack(M); res=[]; W=np.where(ok,c**2,0).astype('f4').reshape(len(I),-1); Y=np.where(ok,u,0).astype('f4').reshape(len(I),-1); kf=ok.reshape(len(I),-1)
    for sel,thr_r,thr_z in ((R.dt<=97/365.25,2,4),(R.dt<=24.5/365.25,3,3)):
        d=R.dt*sel; n=kf[sel].sum(0); q=np.flatnonzero(n>=30); v=np.full(N*N,np.nan,'f4'); s=v.copy()
        for k in range(0,len(q),20000):
            j=q[k:k+20000]
            with np.errstate(all='ignore'): r=-(1/K4)*((M*d)@(W[:,j]*Y[:,j]))/((M*d*d)@W[:,j])
            v[j]=r[0]; b=r[1:]; md=np.nanmedian(b,0); s[j]=1.4826*np.nanmedian(abs(b-md),0)
        v=v.reshape(N,N); s=s.reshape(N,N); g=np.isfinite(v); v=v-local_fit(R,v,g&~R.ice); ctl=v[g&R.ok&np.isfinite(v)]; sc=1.4826*np.median(abs(ctl-np.median(ctl))) if len(ctl)>50 else 9.
        vis=(abs(R.sens)>=.3)&~R.layover&~R.shadow&(R.slope>=20)&np.isfinite(v)
        with np.errstate(all='ignore'): r=v/R.sens; sg=np.sqrt(s**2+sc**2)/abs(R.sens); a=np.minimum(r/thr_r,(r/sg)/thr_z)
        res.append(np.where(vis,a,-9e9))
    return np.nan_to_num(np.maximum(*res),nan=-9e9).astype('f4')
# ---------- objects ----------
S8=np.ones((3,3))
def clusters(m,minpx=4):
    l,n=ndi.label(m,S8)
    if n==0: return l,0
    k=np.bincount(l.ravel()); keep=k>=minpx; keep[0]=False; mp=np.zeros(n+1,int); mp[keep]=np.arange(1,keep.sum()+1); return mp[l],int(keep.sum())
def thr_for(score,ok,km2,rate,steps=160):
    """Lowest threshold (scanned from high to low, stopping at first excess) whose cluster count is <= rate per 100 km2."""
    v=np.sort(score[ok&(score>-1e8)])[::-1]; lim=rate*km2/100; best=v[0]+1e-6 if len(v) else 9e9
    for n in np.unique(np.geomspace(4,max(5,.25*len(v)),steps).astype(int)):
        if n>=len(v): break
        if clusters(ok&(score>=v[n]))[1]>lim: break
        best=v[n]
    return float(best)
def hits(score,ok,thr,feet):
    """feet: list of boolean footprints given as (slices, mask)."""
    l,n=clusters(ok&(score>=thr)); sz=np.bincount(l.ravel(),minlength=n+1); out=[]
    for (Y,X),m in feet:
        Y2=slice(max(0,Y.start-3),min(N,Y.stop+3)); X2=slice(max(0,X.start-3),min(N,X.stop+3)); big=np.zeros((Y2.stop-Y2.start,X2.stop-X2.start),bool); big[Y.start-Y2.start:Y.start-Y2.start+m.shape[0],X.start-X2.start:X.start-X2.start+m.shape[1]]=m
        L=l[Y2,X2]; need=min(4,.25*m.sum()); g=ndi.binary_dilation(big,S8,2); h=False
        for i in np.unique(L[big]):
            if i and (L[big]==i).sum()>=need and (L[g]==i).sum()>=.2*sz[i]: h=True; break
        out.append(h)
    return np.array(out,bool),n
