
import os,sys,time
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'./work/fc/code'); import numpy as np, fc_core as F, fc_run as X; from fc_core import m
rng=np.random.default_rng(0); HS=(160,180); K=240; R=F.Reg(); yy,xx=np.mgrid[:160,:180]; R.h=(m.G(rng.normal(size=HS),12)*9000+4500).astype('f4'); R.px,R.py=98.,110.9
R.dt=rng.choice([12,24,36,48,72,96],K).astype('f4')/365.25; R.sh=R.dt<=24.5/365.25; R.per=np.r_[np.ones(K//2,int),np.full(K-K//2,2)]
gy,gx=np.gradient(m.G(R.h,1.)); gx=gx/R.px; gy=-gy/R.py; mm=np.hypot(gx,gy)+1e-6; n=np.sqrt(1+mm**2); R.dx,R.dy,R.dz=-gx/mm/n,-gy/mm/n,-mm/n; R.slope=np.degrees(np.arctan(mm))
R.sens=.6*R.dx-.1*R.dy+.75*R.dz; R.sg=np.where(R.sens>=0,1,-1).astype('f4'); R.hp=(R.h-m.G(R.h,15))/1000; R.has=np.ones(HS,bool); R.ice=m.G(rng.normal(size=HS),4)>.12; R.ok=R.has&~R.ice&(R.slope>=5)
R.c=np.clip(.35+m.G(rng.normal(size=HS),4)*2+rng.normal(size=(K,)+HS)*.1,.03,.9).astype('f4'); R.w=np.angle(np.exp(1j*(rng.normal(size=(K,)+HS)*.9+rng.normal(size=(K,1,1))*3*R.hp+rng.normal(size=(K,1,1))*yy/40))).astype('f4')
f,wt,w1,S,C=F.reference(R,R.w,R.c); f0,wt0=m.reference(R,R.w,R.c); print('reference max diff',abs(np.angle(np.exp(1j*(f-f0)))).max(),abs(wt-wt0).max())
o=F.sums(f,wt,R.dt,R.sh,R.per); grp=np.array([R.sh,R.sh&(R.per==1),R.sh&(R.per==2)]); rate,se,sw,disp,cube=m._stacks(f0,wt0,R.dt,grp,3,m.VG)
v=abs(R.sens)>=.3; 
for i,run in enumerate(F.RUNS):
    a,r,v1,v2=F.scoremaps(R,o,run,R.sens); t=np.clip(rate[i]/se[i],-30,30); s1=m.smooth_score(np.where(v,t,-9e9).astype('f4'),1); print(run,'S1z diff',abs(s1-a['S1'])[v].max(),'range',a['S1'][v].min(),a['S1'][v].max())
    if run=='all':
        j0=len(m.VG)//2; Cg=np.stack([m.G(q,1) for q in cube]); s2=Cg[j0+1:].max(0)-Cg[j0]-np.maximum(Cg[:j0].max(0)-Cg[j0],0); print('S2 diff',abs(s2-a['S2'])[v].max(),a['S2'][v].max()); rev=r; vm=v2
fr,wr,*_=F.reference(R,-R.w,R.c); ar,_,_,_=F.scoremaps(R,F.sums(fr,wr,R.dt,R.sh,R.per),'all',R.sens); print('reversed map diff',abs(ar['S1']-rev['S1'])[v].max(),abs(ar['S2']-rev['S2'])[v].max())
# local planting against full recomputation in the reversed stack
sr=R.ok&v; base={}; 
for run in F.RUNS: base.update({(run,k):q for k,q in F.scoremaps(R,o,run,R.sens)[1].items()})
got=[]
orig=F.scoremaps
for A,rt in ((.5,20),(1.,50),(.1,10)):
    y,x=np.argwhere(sr[60:100,60:110]&(R.slope[60:100,60:110]>10))[7]+60; fp=X.footprint(R,y,x,A,rng); st=rng.bit_generator.state; keep=[]
    F.scoremaps=lambda *q: (keep.append(orig(*q)),keep[-1])[1]
    X.plant_hits(R,base,wt,-w1,-S,C,sr,{r:dict(S1=1e9-1,S2=1e9-1) for r in F.RUNS},fp,rt,rng); X.F.scoremaps=F.scoremaps=orig
    loc=keep[0][0]; rng.bit_generator.state=st
    PY,PX,p=fp; fph=-m.K4*R.sens[PY,PX]*p*rt; ph=R.dt[:,None,None]*fph; gy,gx=np.gradient(fph); gam=abs(np.sinc(R.dt[:,None,None]*gx/2/np.pi)*np.sinc(R.dt[:,None,None]*gy/2/np.pi)); c0=np.clip(R.c[:,PY,PX],.02,.98); c1=c0*np.clip(gam,.02,1); sd=np.sqrt(np.maximum((1/c1**2-1)-(1/c0**2-1),0)/20); nz=np.clip(rng.normal(size=ph.shape)*sd,-np.pi,np.pi)
    w=-R.w.copy(); c=R.c.copy(); w[:,PY,PX]=np.angle(np.exp(1j*(w[:,PY,PX]+ph+nz))); c[:,PY,PX]=c1; ff,ww,*_=F.reference(R,w,c); full=orig(R,F.sums(ff,ww,R.dt,R.sh,R.per),'all',R.sens)[0]
    Y=slice(max(0,PY.start-9),PY.stop+9); XX=slice(max(0,PX.start-9),PX.stop+9); q=v[Y,XX][5:-5,5:-5]; print('plant',A,rt,'local vs full: S1 max diff',abs(loc['S1']-full['S1'][Y,XX])[5:-5,5:-5][q].max().round(3),'of',full['S1'][Y,XX][5:-5,5:-5][q].max().round(2),'| S2',abs(loc['S2']-full['S2'][Y,XX])[5:-5,5:-5][q].max().round(4),'of',full['S2'][Y,XX][5:-5,5:-5][q].max().round(3))
t=time.time()
for _ in range(10): X.plant_hits(R,base,wt,-w1,-S,C,sr,{r:dict(S1=3.,S2=.2) for r in F.RUNS},fp,20,rng)
print('s per plant (240 pairs, 0.1 km2)',(time.time()-t)/10)
fp=X.footprint(R,80,80,1.,rng); t=time.time(); [X.plant_hits(R,base,wt,-w1,-S,C,sr,{r:dict(S1=3.,S2=.2) for r in F.RUNS},fp,20,rng) for _ in range(5)]; print('1 km2',(time.time()-t)/5)
t=time.time(); F.reference(R,R.w,R.c); t1=time.time(); F.sums(f,wt,R.dt,R.sh,R.per); print('scaled to 260k px, 360 pairs: reference',round((t1-t)*260000/28800*1.5),'s sums',round((time.time()-t1)*260000/28800*1.5),'s')
