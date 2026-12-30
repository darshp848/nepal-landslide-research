"""fillcat core. Uses mlcore.py (mlscan) and fm_lib_frozen_copy.py (fastmovers) UNCHANGED; adds only plumbing:
rectangular blocks, aligned loading, two periods in one pass, joint thresholds over looks, planted tests done locally, unit bookkeeping.
Sign: displacement + = towards the satellite; every score map is + for DOWNSLOPE motion. cm, years, radians."""
import os,sys,json,glob,datetime as dt,numpy as np,cv2
cv2.setNumThreads(1); H0=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H0)
import mlcore as m, fm_lib_frozen_copy as fm
P='./work/fc/'; HH,WW=906,2053; W0,N0,ST=84.491,28.747,.001; MARG=40
FAST={1:['20181115','20191115'],2:['20221115','20231115']}; RUNS=('all','p1','p2')
TRACKS={'085A':['085A_06253_131313','085A_06053_131313'],'012A':['012A_06241_131313','012A_06041_131313'],'019D':['019D_06217_131313'],'121D':['121D_06267_131313','121D_06067_131313']}
TAG=os.environ.get('FC_TAG','')            # FC_TAG=null_ : dry run on data whose sign is drawn at random per pair (no real result can appear)
RATES=(3,5,10,20,50); AREAS=(.1,.5,1.); BUDGET=1.; TRUST=.05; NEEDX=.8
COLS=np.linspace(0,WW,6).round().astype(int); ROWS=np.linspace(0,HH,3).round().astype(int)      # 5 x 2 blocks of 0.41 x 0.45 degree
BLOCKS=[(f'B{r}{c}',ROWS[r],ROWS[r+1],COLS[c],COLS[c+1]) for r in range(2) for c in range(5)]
def ext(b): _,y0,y1,x0,x1=b; return max(0,y0-MARG),min(HH,y1+MARG),max(0,x0-MARG),min(WW,x1+MARG)
def grid(): z=np.load('./work/packet/unit_grid.npz'); return z['unit'],z['ids']
def wc():
    z=np.load(P+'wc.npz'); return {k:z[k] for k in z.files}
def geom(f): z=np.load(f'{P}geom/{f}.npz'); return {k:np.nan_to_num(z[k]).astype('f4') for k in ('E','N','U','hgt')}
def pieces(b,G,have=None):
    """(track, frame, mask) for the block: per track the frame that covers most unit ground, then a second frame only where the first is empty (if that adds >=2 % of the block's unit ground)."""
    y0,y1,x0,x1=ext(b); s=(slice(y0,y1),slice(x0,x1)); u=G[s]>0; core=np.zeros_like(u); core[b[1]-y0:b[2]-y0,b[3]-x0:b[4]-x0]=True; u&=core; out=[]
    for t,fs in TRACKS.items():
        cov={f:geom(f)['U'][s]!=0 for f in fs if have is None or f in have}; done=np.zeros_like(u)
        for f in sorted(cov,key=lambda f:-(cov[f]&u).sum()):
            q=cov[f]&~done
            if (q&u).sum()>=.02*max(u.sum(),1): out.append((t,f,q)); done|=cov[f]
    return out
class Reg: pass
def region(f,b,mask,W=None):
    """mlcore.Region's own formulas (copied line by line) on a rectangular, aligned block of the big window."""
    y0,y1,x0,x1=ext(b); s=(slice(y0,y1),slice(x0,x1)); g=geom(f); W=W or wc(); R=Reg(); R.sl=s
    A=json.load(open(f'{P}ifg/{f}/align.json')); SEL=json.load(open(f'{P}ifg/{f}/sel.json')); ps=[(p,q) for q in ('1','2') for p in SEL[q] if p in A]; R.pairs=[p for p,_ in ps]; R.per=np.array([int(q) for _,q in ps])
    R.h=g['hgt'][s]; E,Nn,U=g['E'][s],g['N'][s],g['U'][s]; HS=R.h.shape; R.lat=N0-ST*(y0+y1)/2; R.px=np.cos(np.radians(R.lat))*111.32; R.py=110.9
    K=len(ps); R.w=np.zeros((K,)+HS,'f4'); R.c=np.zeros((K,)+HS,'f4'); R.valid=np.zeros((K,)+HS,bool)
    for k,p in enumerate(R.pairs):
        z=np.load(f'{P}ifg/{f}/{p}.npz'); sc,sp=A[p]
        def cut(a,sh):                                          # aligned = np.roll(a, sh): read the shifted window, zero outside
            i,j=sh; o=np.zeros(HS,a.dtype); ya,yb=max(0,y0-i),min(HH,y1-i); xa,xb=max(0,x0-j),min(WW,x1-j); o[ya+i-y0:yb+i-y0,xa+j-x0:xb+j-x0]=a[ya:yb,xa:xb]; return o
        w=cut(z['w'],sp); R.valid[k]=(w!=0)&mask; R.w[k]=np.where(mask,w,0).astype('f4')/9000; R.c[k]=np.where(mask,cut(z['c'],sc),0).astype('f4')/255
    if TAG=='null_': R.w*=np.random.default_rng(11).choice([-1.,1.],K).astype('f4')[:,None,None]
    R.c[~R.valid]=0; R.t1=np.array([m.yr(p[:8]) for p in R.pairs],'f4'); R.t2=np.array([m.yr(p[9:]) for p in R.pairs],'f4'); R.dt=R.t2-R.t1
    hs=m.G(R.h,1.0); gy,gx=np.gradient(hs); gx=gx/R.px; gy=-gy/R.py; mm=np.hypot(gx,gy)+1e-6
    R.slope=np.degrees(np.arctan(mm)); dz=-mm; n=np.sqrt(1+mm*mm); R.dx=-gx/mm/n; R.dy=-gy/mm/n; R.dz=dz/n
    R.sens=E*R.dx+Nn*R.dy+U*R.dz; R.sg=np.where(R.sens>=0,1,-1).astype('f4')
    r=np.hypot(E,Nn)+1e-6; a=-(gx*E+gy*Nn)/r; inc=np.degrees(np.arccos(np.clip(U,-1,1))); al=np.degrees(np.arctan(a)); R.layover=(al>inc); R.shadow=(-al>90-inc)
    R.hp=(R.h-m.G(R.h,15))/1000; R.has=(U!=0)&(R.h!=0)&mask&(R.valid.mean(0)>.2)
    R.tree=W['tree'][s]; R.icef=W['ice'][s]; R.watf=W['water'][s]; R.ice=(W['ice'][s]+W['water'][s])>.3; R.ok=R.has&~R.ice&(R.slope>=10)
    R.cov=(U!=0)&(R.h!=0)&mask; R.vis=(abs(R.sens)>=.3)&~R.layover&~R.shadow; R.sr=R.ok&R.vis; R.mask=mask; R.E,R.Nn,R.U=E,Nn,U
    y,x=b[1]-y0,b[3]-x0; R.core=np.zeros(HS,bool); R.core[y:y+b[2]-b[1],x:x+b[4]-b[3]]=True; R.coh=R.c[R.dt<=24.5/365.25].mean(0); R.sh=R.dt<=24.5/365.25
    return R
def reference(R,w,c):
    """mlcore.reference, unchanged in method; also returns the pieces the local planted test needs (de-heighted phase and the two smoothed sums)."""
    K=len(w); wt=np.where(R.ok|(R.has&~R.ice),c**2,0).astype('f4'); s=(slice(None),slice(2,None,5),slice(2,None,5))
    a0=np.empty((K,)+R.hp[s[1:]].shape,'f4')
    for k in range(K): a0[k]=np.arctan2(m.G(wt[k]*np.sin(w[k]),15),m.G(wt[k]*np.cos(w[k]),15))[s[1:]]
    sub=(w[s]-a0).reshape(K,-1); b=m._hfit(sub.astype('f4'),wt[s].reshape(K,-1),R.hp[s[1:]].ravel().astype('f4'),np.arange(-8,8.1,.5).astype('f4'))
    f=np.empty_like(w); S=np.empty_like(w); C=np.empty_like(w); w1=np.empty_like(w)
    for k in range(K):
        w1[k]=w[k]-b[k]*R.hp; S[k]=m.G(wt[k]*np.sin(w1[k]),15); C[k]=m.G(wt[k]*np.cos(w1[k]),15); r=w1[k]-np.arctan2(S[k],C[k]); f[k]=-np.arctan2(np.sin(r),np.cos(r))*R.sg
    return f,wt,w1,S,C
VG=m.VG
def sums(f,wt,dt_,sh,per):
    """Additive sums per period: (5, ...) stack sums over pairs up to 24 d and the (49, ...) steady-rate cube over all pairs."""
    HS=f.shape[1:]; o={}
    for q in (1,2):
        T=np.zeros((5,)+HS,'f8'); cr=np.zeros((len(VG),int(np.prod(HS))),'f4'); n=np.zeros(HS,'f4'); ks=np.flatnonzero(per==q)
        for i in range(0,len(ks),32):
            k=ks[i:i+32]; F=f[k].reshape(len(k),-1); q_=wt[k].reshape(len(k),-1); ph=np.outer(VG,dt_[k]).astype('f4'); cr+=np.cos(ph)@(q_*np.cos(F))+np.sin(ph)@(q_*np.sin(F)); n+=wt[k].sum(0)
        for k in ks[sh[ks]]:
            d=float(dt_[k]); a=wt[k]*f[k]*d; T[0]+=a; T[1]+=wt[k]*d*d; T[2]+=a*a; T[3]+=wt[k]*a*d*d; T[4]+=wt[k].astype('f8')**2*d**4
        o[q]=(T,cr.reshape((len(VG),)+HS),n)
    return o
def combine(o,run):
    if run=='p1': return o[1]
    if run=='p2': return o[2]
    return tuple(a+b for a,b in zip(o[1],o[2]))
def scoremaps(R,o,run,sens):
    """S1z (smoothed stack, mlscan setting: smoothing 1) and S2 (wrapped-phase steady-rate search) for downslope (+) and for the sign-reversed data (rev)."""
    T,cr,n=combine(o,run); cube=cr/(n+1e-6); b=T[1]; ok=b>1e-7
    with np.errstate(all='ignore'): r=np.where(ok,T[0]/b,0); e=np.maximum(T[2]-2*r*T[3]+r*r*T[4],0); se=np.where(ok,np.sqrt(e)/b+1e-3,1e3); t=np.clip(r/se,-30,30).astype('f4')
    v=abs(sens)>=.3; z=lambda a:np.where(v,a,-9e9).astype('f4'); j0=len(VG)//2; Cg=np.stack([m.G(a,1) for a in cube]); p=Cg[j0+1:].max(0)-Cg[j0]; q=Cg[:j0].max(0)-Cg[j0]
    return dict(S1=m.smooth_score(z(t),1),S2=z(p-np.maximum(q,0))),dict(S1=m.smooth_score(z(-t),1),S2=z(q-np.maximum(p,0))),(r/m.K4).astype('f4'),(VG[Cg.argmax(0)]/m.K4).astype('f4')
# ---------- fast detector ----------
def in_fast(p,T): return p[9:]<=T and (fm.D(T)-fm.D(p[:8])).days<=120 and fm.days(p)<=60
def win(R,T):
    """fm_lib.Win from an already loaded block (its own formulas); None if there are too few pairs."""
    d=np.array([fm.days(p) for p in R.pairs]); cur=[k for k,p in enumerate(R.pairs) if in_fast(p,T)]; T0=str(int(T[:4])-1)+T[4:]; prev=[k for k,p in enumerate(R.pairs) if in_fast(p,T0) and d[k]<=24]
    if len(cur)<10 or (d[cur]<=24).sum()<4: return None
    s=object.__new__(fm.Win); s.id=T; s.T=T; s.H,s.W=R.h.shape; s.py=.001*111200; s.px=.001*111320*np.cos(np.radians(R.lat)); s.area=s.px*s.py/1e6; h=R.h; s.h=h
    gy,gx=np.gradient(h,s.py,s.px); gy=-gy; s.slope=np.degrees(np.arctan(np.hypot(gx,gy))); s.gx,s.gy=gx,gy; E,N,U=R.E,R.Nn,R.U; ok=(U>0)&R.mask; hn=np.hypot(E,N)+1e-9
    al=np.degrees(np.arctan(-(gx*E+gy*N)/hn)); inc=np.degrees(np.arccos(np.clip(U,-1,1))); s.vis=ok&(al<inc-2)&(-al<90-inc-2); mm=np.sqrt(gx**2+gy**2+(gx**2+gy**2)**2)+1e-9; s.sens=(-gx*E-gy*N-(gx**2+gy**2)*U)/mm
    s.P=[R.pairs[k] for k in cur]; s.rho=R.c[cur].copy(); s.z=np.exp(1j*R.w[cur]).astype('c8'); s.z[s.rho==0]=0; s.un=None; s.dt=d[cur].astype('f4'); s.rhop=R.c[prev].copy() if len(prev) else None; s.dtp=d[prev].astype('f4')
    n=(s.rho[s.dt<=24]>0).sum(0); s.el=(s.slope>=20)&s.vis&(abs(s.sens)>=.2)&(R.tree<.5)&(R.icef<.5)&(R.watf<.1)&(n>=min(8,max(4,.6*(s.dt<=24).sum()))); s.el[:8]=s.el[-8:]=False; s.el[:,:8]=s.el[:,-8:]=False
    if s.el.sum()<2000: return None
    s.flatten(); return s
def fastmap(w,S=None):
    o=fm.scores(w,S if S is not None else dict(z=w.z,rho=w.rho,un=None,rhop=w.rhop),which=['D6','D5','D5s']); a=o.get('F_D6')
    if a is None: a=np.maximum(o['D6']/fm.NORM['D6'],0)                                   # no year-earlier data: the offset half alone
    v=o['aux']['v6'][0]*np.sign(w.sens); return np.where(w.el,a,-9e9).astype('f4'),v.astype('f4')
