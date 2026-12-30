
"""fastmovers: detectors for slopes that move too fast for standard radar products. Wrapped phase and coherence only."""
import json,datetime as dt,numpy as np,cv2
from scipy.ndimage import maximum_filter
cv2.setNumThreads(1)
C='./work/work/cache'; LAM=5.546576; K=4*np.pi/LAM           # rad per cm of line-of-sight motion
D=lambda e: dt.datetime.strptime(e,'%Y%m%d'); days=lambda p:(D(p[9:])-D(p[:8])).days
NORM=dict(D2=.175,D6=1.178,D6b=9.5,D5n=6.)                        # rough 1-per-100-km2 levels, only used to add two scores
SC=(200.,400.)                                                    # disc radii in metres
def disc(r,px,py,r0=0.):
    n=int(np.ceil(r/min(px,py))); y,x=np.mgrid[-n:n+1,-n:n+1]; d=np.hypot(x*px,y*py); return ((d<=r)&(d>=r0)).astype('f4')
def F2(a,k):
    if np.iscomplexobj(a): return cv2.filter2D(a.real.astype('f4'),-1,k,borderType=0)+1j*cv2.filter2D(a.imag.astype('f4'),-1,k,borderType=0)
    return cv2.filter2D(a.astype('f4'),-1,k,borderType=0)
class Win:
    """One frame window: geometry, masks, pairs."""
    def __init__(s,name,f,T,blank=None,prev=True):
        d=f'{C}/win_al2/{name}_{f}'; g=np.load(d+'/geom.npz'); s.id=f'{name}_{f[:4]}'; s.T=T; tr=g['tr']; H,W=g['U'].shape; s.H,s.W=H,W; s.tr=tr
        s.lat=tr[5]+tr[4]*(np.arange(H)+.5); s.lon=tr[2]+tr[0]*(np.arange(W)+.5); la=s.lat.mean()
        s.py=abs(tr[4])*111200; s.px=tr[0]*111320*np.cos(np.radians(la)); s.area=s.px*s.py/1e6
        dem=g['dem']; dem=np.where(np.isfinite(dem),dem,np.nanmedian(dem)); h=dem.reshape(H,4,W,4).mean((1,3)); s.h=h
        gy,gx=np.gradient(h,s.py,s.px); gy=-gy; s.slope=np.degrees(np.arctan(np.hypot(gx,gy))); s.gx,s.gy=gx,gy
        E,N,U=[np.where(np.isfinite(g[k]),g[k],0) for k in 'ENU']; ok=U>0; hn=np.hypot(E,N)+1e-9
        al=np.degrees(np.arctan(-(gx*E+gy*N)/hn)); inc=np.degrees(np.arccos(np.clip(U,-1,1)))
        s.vis=ok&(al<inc-2)&(-al<90-inc-2); m=np.sqrt(gx**2+gy**2+(gx**2+gy**2)**2)+1e-9
        s.sens=(-gx*E-gy*N-(gx**2+gy**2)*U)/m; wc=g['wc']; s.wc=wc
        j=json.load(open(f'{d}/sel_{T}.json')); s.P=[p for p in j['cur'] if s._has(d,p)]; Q=[p for p in j['prev'] if s._has(d,p)] if prev else []
        L=[np.load(f'{d}/{p}.npz') for p in s.P]
        s.rho=np.stack([l['cc'] for l in L]).astype('f4')/255; s.z=np.exp(1j*np.stack([l['ph'] for l in L]).astype('f4')/1e4).astype('c8'); un=np.stack([l['un'] for l in L])
        s.un=np.where(un==-32768,np.nan,un/300.).astype('f4'); s.dt=np.array([days(p) for p in s.P],'f4'); s.z[s.rho==0]=0
        s.rhop=np.stack([np.load(f'{d}/{p}.npz')['cc'] for p in Q]).astype('f4')/255 if Q else None; s.dtp=np.array([days(p) for p in Q],'f4')
        n=(s.rho[s.dt<=24]>0).sum(0)
        s.el=(s.slope>=20)&s.vis&(abs(s.sens)>=.2)&(wc[...,0]<.5)&(wc[...,1]<.5)&(wc[...,2]<.1)&(n>=min(8,max(4,.6*(s.dt<=24).sum()))); s.el[:8]=s.el[-8:]=False; s.el[:,:8]=s.el[:,-8:]=False
        if blank: la0,lo0,km=blank; s.el&=np.hypot((s.lat[:,None]-la0)*111.2,(s.lon[None]-lo0)*111.32*np.cos(np.radians(la0)))>km
        s.flatten()
    def _has(s,d,p):
        import os; return os.path.exists(f'{d}/{p}.npz')
    def flatten(s):
        """Remove, per pair, one phase-height slope (found on pixel-to-pixel differences) and the 1.5 km smooth phase."""
        dh=np.diff(s.h,axis=1); m=abs(dh)>15; ks=np.linspace(-.03,.03,121); s.kh=[]
        for i in range(len(s.P)):
            w=(s.rho[i][:,1:]*s.rho[i][:,:-1])[m]; q=(s.z[i][:,1:]*np.conj(s.z[i][:,:-1]))[m]*w; x=dh[m]; k=slice(None,None,5)
            c=[np.real(np.sum(q[k]*np.exp(-1j*a*x[k]))) for a in ks]; a=ks[int(np.argmax(c))]; s.kh.append(a)
            z=s.z[i]*np.exp(-1j*a*(s.h-s.h.mean())); s.z[i]=s._hp(z,s.rho[i])
    def _hp(s,z,r):
        b=cv2.GaussianBlur((z*r).real.astype('f4'),(0,0),1500/s.px,sigmaY=1500/s.py)+1j*cv2.GaussianBlur((z*r).imag.astype('f4'),(0,0),1500/s.px,sigmaY=1500/s.py)
        return (z*np.conj(b)/(abs(b)+1e-9)).astype('c8')
def rz(a,el):
    v=a[el&np.isfinite(a)]; m=np.median(v); sd=max(1.4826*np.median(abs(v-m)),(np.quantile(v,.9)-m)/1.2816)+1e-9; return np.where(np.isfinite(a),(a-m)/sd,-9).astype('f4')
def resid(y,x,el,nb=20,scale=True):
    """y minus its binned median on x, scaled by the binned MAD (over eligible ground)."""
    v=el&np.isfinite(x)&np.isfinite(y); q=np.quantile(x[v],np.linspace(0,1,nb+1)); c=[];m=[];s=[]
    for a,b in zip(q[:-1],q[1:]):
        k=v&(x>=a)&(x<=b); t=y[k]; c.append(np.median(x[k])); m.append(np.median(t)); s.append(1.4826*np.median(abs(t-m[-1]))+1e-6)
    if not scale: return y-np.interp(x,c,m)
    s=np.maximum(s,.3*np.median(s)); return (y-np.interp(x,c,m))/np.interp(x,c,s)
def prep(w): return dict(z=w.z,rho=w.rho,un=w.un,rhop=w.rhop)
def scores(w,S=None,which=None):
    """All detector score maps (robust z, maximum over two disc radii). S: optional replacement data (planted)."""
    S=S or prep(w); z,rho,un,rhop=S['z'],S['rho'],S['un'],S['rhop']; dt=w.dt; el=w.el; out={}; aux={}
    s12=np.flatnonzero(dt<=12); 
    if len(s12)<4: s12=np.flatnonzero(dt<=24)
    s24=np.flatnonzero(dt<=24); lg=np.flatnonzero((dt>=36)&(dt<=60)); do=lambda k: which is None or k in which
    zr=z*rho; per={}
    def add(k,a,raw=False): per.setdefault(k,[]).append(np.where(np.isfinite(a),a,-9).astype('f4') if raw else rz(a,el))   # raw: score already on an absolute 0-1 or 0-2 scale
    if do('D1'):
        nx=dn=ny=0; vx=vy=0
        for i in s12:
            zx=z[i][:,1:]*np.conj(z[i][:,:-1]); zy=z[i][1:]*np.conj(z[i][:-1]); wx=rho[i][:,1:]*rho[i][:,:-1]; wy=rho[i][1:]*rho[i][:-1]
            a=np.angle(zx)*wx; b=np.angle(zy)*wy; nx=nx+a; ny=ny+b; vx=vx+a*a; vy=vy+b*b
        tx=np.zeros((w.H,w.W),'f4'); ty=tx.copy(); tx[:,1:]=nx/np.sqrt(vx+1e-6); ty[1:]=ny/np.sqrt(vy+1e-6); g=np.hypot(tx,ty)
    if do('D3'):
        ix={p:i for i,p in enumerate(w.P)}; cl=0;ex=0;n=0
        for p in w.P:
            for q in w.P:
                if q[:8]==p[9:] and f'{p[:8]}_{q[9:]}' in ix and days(p)<=24 and days(q)<=24:
                    a,b,c=ix[p],ix[q],ix[f'{p[:8]}_{q[9:]}']; m=(rho[a]*rho[b]*rho[c]>0); cl=cl+m*(1-(z[a]*z[b]*np.conj(z[c])).real); ex=ex+m*(3-rho[a]**2-rho[b]**2-rho[c]**2); n=n+m
    for r in SC:
        ki=disc(r,w.px,w.py); kr=disc(r+600,w.px,w.py,r+200); ni,nr=ki.sum(),kr.sum()
        if do('D1'): add('D1',F2(g,ki)/ni)
        if do('D2'):
            nb=2*max(1,int(round(r/w.px)))+1; box=lambda a: cv2.boxFilter(a.astype('f4'),-1,(nb,nb),normalize=False,borderType=0)
            y,x=np.mgrid[:w.H,:w.W].astype('f4'); den=sum(box(rho[i]) for i in s24); P0=None; best=np.full((w.H,w.W),-1,'f4'); g_=np.arange(-2.8,2.81,.7)
            for a in g_:
                for b in g_:
                    P=0
                    for i in s24:
                        q=zr[i]*np.exp(-1j*(a*x+b*y)*(dt[i]/12)); P=P+np.hypot(box(q.real),box(q.imag))
                    P=P/(den+1e-6)
                    if abs(a)<1e-6 and abs(b)<1e-6: P0=P
                    best=np.maximum(best,P)
            add('D2',best-P0,True)
        if do('D3') and not np.isscalar(cl):
            nn=F2(n.astype('f4'),ki); nn=np.where(nn>=.5*ni*n.max(),nn,np.nan); add('D3',resid(F2(cl,ki)/nn,F2(ex,ki)/nn,el,scale=False),True)
        rs=rho[s12].mean(0); rs24=rho[s24].mean(0)
        if do('D4') and len(lg)>=3:
            a=F2(rs,ki)/ni; b=F2(rho[lg].mean(0),ki)/ni; v=-resid(b,a,el); v[a<.3]=0; add('D4',v)
        if do('D5') or do('D5s'):
            q=np.log((F2(rs24,ki)/ni+.02)/(F2(rs24,kr)/nr+.02)); add('D5s',-q)
            if rhop is not None and (w.dtp<=24).sum()>=4:
                r0=rhop[w.dtp<=24].mean(0); q0=np.log((F2(r0,ki)/ni+.02)/(F2(r0,kr)/nr+.02)); add('D5',-(q-q0)); add('D5n',resid(-(q-q0),F2(r0,ki)/ni,el))
        if do('D6') or do('D6b') or do('B'):
            u=np.arange(len(dt)); A=np.stack([F2(zr[i],ki)/ni for i in u]); R=np.stack([F2(zr[i],kr)/nr for i in u]); q=A*np.conj(R)/(abs(R)+1e-6)*np.sqrt(abs(R)); W=abs(q).sum(0)+1e-6
            q=q/W; S0=q.real.sum(0); vs=np.arange(-42,42.1,3); b=np.full(S0.shape,-1,'f4'); vb=np.zeros_like(b)
            for v in vs:
                P=abs(np.tensordot(np.exp(-1j*(-K*v/365.25*dt)),q,(0,0))); m=P>b; b[m]=P[m]; vb[m]=v
            add('D6',b-S0,True); aux.setdefault('v6',[]).append(vb); add('D6b',resid(1-S0,-W/len(dt),el))
        if do('B'):
            num=den=0; res=[]; X=[]
            for i in range(len(dt)):
                m=np.isfinite(un[i])&(rho[i]>.1); f=m.astype('f4'); u0=np.where(m,un[i],0)
                a=F2(u0*f,ki)/(F2(f,ki)+1e-3); b=F2(u0*f,kr)/(F2(f,kr)+1e-3); g1=(F2(f,ki)>.4*ni)&(F2(f,kr)>.3*nr); hh=F2(w.h*f,ki)/(F2(f,ki)+1e-3)-F2(w.h*f,kr)/(F2(f,kr)+1e-3)
                y=a-b; k=g1&el
                if k.sum()>200: c=np.sum(y[k]*hh[k])/np.sum(hh[k]**2); y=y-c*hh; y=y-np.median(y[k])
                X.append(np.where(g1,y,np.nan))
            X=np.stack(X); g1=np.isfinite(X); Y=np.where(g1,X,0); d=dt[:,None,None]; n=g1.sum(0); den=(g1*d*d).sum(0)+1e-6
            s=(Y*d).sum(0)/den; se=np.sqrt((g1*(Y-s*d)**2).sum(0)/np.maximum(n-1,1)/den); bad=n<.4*len(dt); los=-s/K*365.25; se=se/K*365.25     # cm/yr towards the radar
            dn=los*np.sign(w.sens); dn[bad]=np.nan; add('Br',np.where(np.isfinite(dn),dn,0)); add('Bt',np.where(bad,0,dn/(se+1.))); aux.setdefault('vB',[]).append(dn)
    for k,v in per.items(): out[k]=np.maximum.reduce(v)
    if 'D5n' in out:
        for p in ('D2','D6','D6b'):
            if p in out: out['F_'+p]=np.maximum(out[p]/NORM[p],0)+np.maximum(out['D5n']/NORM['D5n'],0)
    out['aux']=aux; return out
def finds(w,s,thr,el=None):
    """Local maxima above thr on eligible ground, stronger ones suppress others within 500 m."""
    el=w.el if el is None else el; a=np.where(el,s,-99); k=disc(500,w.px,w.py)>0; m=(a>=thr)&(a==maximum_filter(a,footprint=k)); return np.argwhere(m)
def goldstein(z,rho,alpha=.6,n=32,st=8):
    H,W=z.shape; q=np.pad(z*rho,((n,n),(n,n))); o=np.zeros_like(q); win=np.outer(np.hanning(n),np.hanning(n)).astype('f4')
    for i in range(0,H+n,st):
        for j in range(0,W+n,st):
            f=np.fft.fft2(q[i:i+n,j:j+n]*win); a=abs(f); a=cv2.blur(a.astype('f4'),(3,3)); o[i:i+n,j:j+n]+=np.fft.ifft2(f*(a/(a.max()+1e-9))**alpha)*win
    return o[n:n+H,n:n+W]
def unwrap(z,rho):
    import snaphu,contextlib,io,os,tempfile
    g=goldstein(z,rho); g=(g/(abs(g)+1e-9)).astype('c8'); m=rho>0.02
    u,cc=snaphu.unwrap(np.where(m,g,0).astype('c8'),np.clip(rho,0,1).astype('f4'),nlooks=20.,cost='smooth',init='mcf'); return np.where(m&(rho>=.1),u,np.nan).astype('f4')
def shape_patch(w,cy,cx,A,profile,osf=5):
    """Footprint of area A (km2), 1.5 times longer downslope than wide, sampled osf x osf per pixel. Returns slices and relative motion 0-1."""
    b=np.sqrt(A*1e6/(1.5*np.pi)); a=1.5*b; n=int(np.ceil((a+150)/min(w.px,w.py)))+1; ys=slice(cy-n,cy+n+1); xs=slice(cx-n,cx+n+1); m=(2*n+1)*osf
    t=(np.arange(m)+.5)/osf-.5-n; X,Y=np.meshgrid(t*w.px,-t*w.py); k=disc(300,w.px,w.py); gx,gy=np.sum(w.gx[cy-3:cy+4,cx-3:cx+4]),np.sum(w.gy[cy-3:cy+4,cx-3:cx+4]); u=np.hypot(gx,gy)+1e-9; ux,uy=-gx/u,-gy/u
    p=X*ux+Y*uy; q=-X*uy+Y*ux; r=np.hypot(p/a,q/b)
    if profile=='bowl': s=np.where(r<1,np.cos(np.pi/2*r)**2,0)
    else: s=np.clip((1-r)*b/50.,0,1)          # block with a 50 m sheared rim
    return ys,xs,s,a,b
def plant(w,items,rng,sr=.1,L=30,floor=.08,prev_too=False,base=None):
    """Add motion to real pairs. items: (cy,cx,A km2,v m/yr LOS,profile). sr: random internal strain as a share of the motion."""
    S=base or dict(z=w.z.copy(),rho=w.rho.copy(),un=w.un,rhop=None if w.rhop is None else w.rhop.copy()); foot=[]
    for cy,cx,A,v,prof in items:
        ys,xs,s,a,b=shape_patch(w,cy,cx,A,prof); osf=5; hh=s.shape[0]//osf; sg=np.sign(w.sens[cy,cx]); red=lambda q:q.reshape(hh,osf,hh,osf).mean((1,3)); m=red(s); foot.append((ys,xs,m>.25))
        def fac(t):
            ph=-K*sg*v*100*t/365.25*s; return red(np.exp(1j*ph-(sr*ph)**2/2))
        for i,t in enumerate(w.dt):
            Fm=fac(t); r=S['rho'][i][ys,xs]; zz=S['z'][i][ys,xs]; n=(rng.normal(size=Fm.shape)+1j*rng.normal(size=Fm.shape))*np.sqrt(np.clip(1-abs(Fm)**2,0,1)/L/2)
            q=r*zz*Fm+n*(r>0); S['z'][i][ys,xs]=q/(abs(q)+1e-9); Fb=abs(cv2.blur(Fm.real,(3,3))+1j*cv2.blur(Fm.imag,(3,3))); S['rho'][i][ys,xs]=np.where(r>0,np.maximum(r*Fb,np.minimum(r,floor+.04*rng.random(Fm.shape))),0)
        if prev_too and S['rhop'] is not None:
            for i,t in enumerate(w.dtp): Fm=fac(t); r=S['rhop'][i][ys,xs]; Fb=abs(cv2.blur(Fm.real,(3,3))+1j*cv2.blur(Fm.imag,(3,3))); S['rhop'][i][ys,xs]=np.maximum(r*Fb,np.minimum(r,floor+.04*rng.random(Fm.shape)))
    return S,foot
def hit(w,s,foot,el=None):
    """Highest score on eligible ground inside the footprint grown by one pixel."""
    el=w.el if el is None else el; o=[]
    for ys,xs,m in foot:
        g=cv2.dilate(m.astype('u1'),np.ones((3,3),'u1'))>0; v=np.where(el[ys,xs]&g,s[ys,xs],-99); o.append(float(v.max()))
    return np.array(o)
