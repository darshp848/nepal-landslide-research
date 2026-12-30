
"""Collapses, flow arrivals, detection times, people-minutes and greedy selection (used by steps 4-7)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json; from numba import njit; from fn_core import *
NH=251; TSTEP=0.25; TMAX=600.0
class Grid:
    def __init__(s,C):
        g=np.load(C+"/grid.npz")
        for k in g.files: setattr(s,k,g[k])
        s.h,s.w=s.z.shape; s.T=rasterio.Affine(*s.T); s.cal=json.load(open(C+"/calib.json")); s.tr=xy(32645)
        gy,gx=np.gradient(s.z,30.0); s.slope=np.degrees(np.arctan(np.hypot(gx,gy))).ravel(); s.nn=s.dn.size
        s.ny,s.nx=s.rep//s.w,s.rep%s.w
        # per reach: people by height above river, and valley cross-section by water depth
        m=(s.cn>=0)&(s.hand<NH-1); b=s.hand[m].astype(int); n=s.cn[m]
        s.popz=np.cumsum(np.bincount(n*NH+b,weights=s.pop.ravel()[m],minlength=s.nn*NH).reshape(s.nn,NH),1)
        cnt=np.bincount(n*NH+b,minlength=s.nn*NH).reshape(s.nn,NH).astype(np.float64)
        s.len=np.maximum(np.bincount(s.node[s.node>=0],minlength=s.nn)*36.0,200.0)   # mean D8 step about 36 m
        vol=np.cumsum(np.cumsum(cnt,1),1)*900.0; s.area=np.concatenate([np.zeros((s.nn,1)),vol[:,:-1]],1)/s.len[:,None]  # m2 at depth 0..250 m
    def cell(s,lo,la): a,b=~s.T*s.tr.transform(lo,la); return int(b)*s.w+int(a)
def sources(g,valley,n,rng,zmin=4000.,smin=35.,bexp=(.4,.9),V=(1e6,2e8)):
    u=g.uA if valley=="A" else g.uB
    c=np.flatnonzero((u>0)&(g.slope>=smin)&(g.z.ravel()>=zmin)); i=rng.choice(c,n)
    b=rng.uniform(*bexp,n); q=rng.uniform(0,1,n); lo,hi=V[0]**-b,V[1]**-b; vol=(lo-q*(lo-hi))**(-1/b)
    return i,vol,c.size*9e-4
def simulate(g,cells,vol,rng,mobile=.5,speed=1.0,sigma=None,sigQ=.9,fix=None,rise=1.0,hfac=1.0):
    """Returns per event: reaches on the path, distance and arrival (min) at each, people exposed, flood height."""
    c,X0,p=g.cal["c"],g.cal["X0"],g.cal["p"]; sig=g.cal["sigma"] if sigma is None else sigma; n=len(cells)
    f=np.exp(rng.normal(0,1,n)*sig)*speed; qf=np.exp(rng.normal(0,1,n)*sigQ); mob=rng.uniform(0,1,n)<mobile; q0=np.exp(rng.uniform(np.log(.01),np.log(.12),n))
    if fix: f=fix.get("f",f); qf=fix.get("qf",qf); mob=fix.get("mob",mob); q0=fix.get("q0",q0)
    out=[]; zf=g.z.ravel(); a=g.acc
    for e in range(n):
        P=path(g.down,cells[e]); st=np.hypot(np.diff(P//g.w),np.diff(P%g.w))*30; d=np.concatenate([[0],np.cumsum(st)]); nd=g.node[P]
        zz=mono(np.where(nd>=0,g.bed[P],zf[P])); 
        if not mob[e]:
            hl=10**(.62419-.15666*np.log10(vol[e])); k=np.flatnonzero((d>300)&((zz[0]-zz)<hl*d)); 
            if k.size: P,d,zz,nd=P[:k[0]+1],d[:k[0]+1],zz[:k[0]+1],nd[:k[0]+1]
        if d.size<5: out.append(None); continue
        v,t,Q=flow(d,zz,vol[e],c,X0,p,f=f[e],base=q0[e],acc_km2=a[P]*9e-4)
        ok=np.flatnonzero(nd>=0)
        if ok.size==0: out.append(dict(n=np.empty(0,np.int32),d=np.empty(0),t=np.empty(0),pop=np.empty(0),h=np.empty(0),D=d[::20],TT=t[::20]/60,mob=mob[e],f=f[e])); continue
        first=np.concatenate([[True],nd[ok][1:]!=nd[ok][:-1]]); s0=ok[first]; s1=np.concatenate([s0[1:],[nd.size]])-1; mid=(s0+s1)//2; N=nd[s0]
        base=q0[e]*a[P[mid]]*9e-4; Qe=(Q[mid]-base)*qf[e]; ar=g.area[N]
        hh=np.array([np.interp((Qe[k]+base[k])/v[mid[k]],ar[k],np.arange(NH)) for k in range(N.size)]); hb=np.array([np.interp(base[k]/3.0,ar[k],np.arange(NH)) for k in range(N.size)])
        hh=hb+hfac*(hh-hb); hh=np.where(hh-hb>=rise,hh,0.0); pop=np.where(hh>0,g.popz[N,np.minimum(hh.astype(int),NH-1)],0.0)
        out.append(dict(n=N,d=d[mid],t=t[mid]/60,pop=pop,h=hh,Q=Qe,D=d[::20],TT=t[::20]/60,mob=mob[e],f=f[e]))
    return out
@njit
def _benefit(t,pop,delay,cap,nt,step):
    o=np.zeros(nt)
    for k in range(t.size):
        if pop[k]<=0: continue
        for j in range(nt):
            u=t[k]-j*step-delay
            if u<=0: break
            o[j]+=pop[k]*(u if u<cap else cap)
    return o
def benefit(ev,delay=2.0,cap=60.0):
    nt=int(TMAX/TSTEP)+1; B=np.zeros((len(ev),nt),np.float32)
    for e,x in enumerate(ev):
        if x is not None and x["n"].size: B[e]=_benefit(x["t"],x["pop"],delay,cap,nt,TSTEP)
    return B
def look(B,tau):
    """People-minutes for alarm times tau (events x candidates); inf means no alarm."""
    j=np.where(np.isfinite(tau),np.ceil(np.maximum(tau,0)/TSTEP),B.shape[1]-1).astype(np.int64); j=np.minimum(j,B.shape[1]-1)
    M=np.take_along_axis(B,j,1); M[~np.isfinite(tau)]=0; return M
def used_nodes(evs):
    return np.unique(np.concatenate([x["n"] for ev in evs for x in ev if x is not None]))
def tau_stream(ev,cand,rng,reach=1000.,delay=1.0,pdet=.95,qmin=100.,late=None):
    ix=-np.ones(cand.max()+1,np.int64); ix[cand]=np.arange(cand.size); M=np.full((len(ev),cand.size),np.inf,np.float32); hit=rng.uniform(0,1,M.shape)<pdet
    for e,x in enumerate(ev):
        if x is None or x["n"].size==0: continue
        n=x["n"]; ok=(n<ix.size); ok[ok]&=ix[n[ok]]>=0; ok&=x["Q"]>=qmin if "Q" in x else True
        if ok.any(): M[e,ix[n[ok]]]=np.interp(np.maximum(x["d"][ok]-reach,0),x["D"],x["TT"])+delay+(rng.uniform(0,late,ok.sum()) if late else 0)
    M[~hit]=np.inf; return M
def tau_infra(g,ev,cand,rng,radius=5000.,delay=2.0,pdet=.85,qmin=100.):
    from scipy.spatial import cKDTree
    XY=np.column_stack([g.nx,g.ny])*30.0; t=cKDTree(XY[cand]); M=np.full((len(ev),cand.size),np.inf,np.float32); hit=rng.uniform(0,1,M.shape)<pdet; cache={}
    for e,x in enumerate(ev):
        if x is None or x["n"].size==0: continue
        for n,tt,q in zip(x["n"],x["t"],x["Q"]):
            if q<qmin: continue
            if n not in cache: j=np.array(t.query_ball_point(XY[n],radius),np.int64); cache[n]=(j,np.hypot(*(XY[cand[j]]-XY[n]).T)/340/60 if j.size else None)
            j,s=cache[n]
            if j.size: M[e,j]=np.minimum(M[e,j],tt+s+delay)
    M[~hit]=np.inf; return M
STATIONS={"KKN":(85.279,27.80),"KTNP2":(85.315,27.712),"KNSET":(85.3025,27.6534)}
def tau_seismic(g,cells,vol,rng,delay=3.0,vmin=1e6,r27=100.,pdet=.9):
    xs=np.array([g.tr.transform(*p) for p in STATIONS.values()]); X=g.T.c+(cells%g.w+.5)*30; Y=g.T.f-(cells//g.w+.5)*30
    dist=np.hypot(X[:,None]-xs[:,0],Y[:,None]-xs[:,1]).min(1)/1000; R=r27*np.sqrt(vol/27e6)
    return np.where((vol>=vmin)&(dist<=R)&(rng.uniform(0,1,len(vol))<pdet),delay+dist/3.5/60,np.inf),dist
def greedy(M,k,base=None,allow=None):
    """Facility-location greedy: value = mean over events of the best alarm. base = value already given by other means."""
    cur=np.zeros(M.shape[0],np.float32) if base is None else base.astype(np.float32).copy(); S=[]; F=[]; al=np.ones(M.shape[1],bool) if allow is None else allow.copy()
    for _ in range(k):
        gain=np.maximum(M,cur[:,None]).mean(0); gain[~al]=-1; j=int(np.argmax(gain)); S.append(j); al[j]=False; cur=np.maximum(cur,M[:,j]); F.append(float(cur.mean()))
    return S,F
def value(M,S,base=None):
    v=M[:,S].max(1) if len(S) else np.zeros(M.shape[0],np.float32)
    return v if base is None else np.maximum(v,base)
def second(tau,S):
    """Alarm only when two sensors agree: second-earliest alarm."""
    x=np.sort(tau[:,S],1); return x[:,1:2] if x.shape[1]>1 else np.full((tau.shape[0],1),np.inf)
def rules(g,valley,cand,k,src_cells):
    """Simple siting rules R1-R4 as lists of positions in cand."""
    pos={int(n):i for i,n in enumerate(cand)}; XY=np.column_stack([g.nx,g.ny])*30.0; out={}
    from scipy.spatial import cKDTree
    t=cKDTree(XY[cand]); near=t.query_ball_point(XY[cand],1500); p60=g.popz[cand,60]; s=np.array([p60[j].sum() for j in near]); o=[]; al=s.copy()
    while len(o)<k: j=int(np.argmax(al)); o.append(j); al[t.query_ball_point(XY[cand[j]],3000)]=-1
    out["R1 largest towns"]=o
    # main river: follow the largest inflow upstream from Devghat, entering this valley at its mouth
    mouth=int(g.iA if valley=="A" else g.iB); down=path(g.down,mouth); dn_nodes=[int(x) for x in dict.fromkeys(g.node[down].tolist()) if x in pos]
    acc=g.acc[g.rep]; up=[]; cur=int(g.node[mouth]); kids={}
    for i,d in enumerate(g.dn): kids.setdefault(int(d),[]).append(i)
    while acc[cur]*9e-4>=300: 
        up.append(cur); ch=kids.get(cur,[]); 
        if not ch: break
        cur=max(ch,key=lambda i:acc[i])
    devn=int(g.node[int(g.dev)]); trunk=[n for n in dn_nodes if g.dist[g.rep[n]]>=g.dist[int(g.dev)]]
    stem=[n for n in up[::-1] if n in pos]+[n for n in trunk if n not in up]; out["_stem"]=stem
    out["R2 evenly spaced"]={m:[pos[stem[int((i+.5)*len(stem)/m)]] for i in range(m)] for m in range(1,k+1)}
    if valley=="A": b=int(g.node[path(g.down,g.cell(85.3785,28.2772))[0:200]][g.node[path(g.down,g.cell(85.3785,28.2772))[0:200]]>=0][0])
    else: b=stem[0]
    if b not in pos: b=min(stem,key=lambda n:np.hypot(*(XY[n]-XY[b])))
    i=stem.index(b) if b in stem else 0; order=sorted(range(len(stem)),key=lambda q:(abs(q-i),q)); out["R3 border first"]=[pos[stem[q]] for q in order[:k]]
    # side valleys: rank reaches that join the main river by the start area above them
    sc=np.zeros(g.nn); np.add.at(sc,g.cn[src_cells][g.cn[src_cells]>=0],1.0)
    for n in np.argsort(-g.dist[g.rep]): 
        if g.dn[n]>=0: sc[g.dn[n]]+=sc[n]
    ss=set(stem); tr=[n for n in cand if int(g.dn[n]) in ss and int(n) not in ss]; tr=sorted(tr,key=lambda n:-sc[n]); out["R4 side-valley mouths"]=[pos[int(n)] for n in tr[:k]]
    return out
