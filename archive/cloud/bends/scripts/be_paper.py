"""Step 2: library of routes, test slides in real noise, share of right valleys. Usage: be_paper.py lib | test"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_core import *; from fn_model import Grid; from fn_core import path
import pickle,time; from scipy.spatial import cKDTree
C=W+"/cache"; NL=120; NE=300
def side(g,cell):
    P=path(g.down,int(cell)); a=g.acc[P]*9e-4; k=int(np.argmax(a>300)) if (a>300).any() else a.size-1
    return int(P[max(k-1,0)])
def start_cells(g):
    s=(g.slope>=35)&(g.z.ravel()>=4000)&(g.dist.ravel()>30000); A=np.flatnonzero(s&(g.uA>0)); B=np.flatnonzero(s&(g.uB>0)); o=np.flatnonzero(s&(g.uA==0)&(g.uB==0))
    q=lambda c:np.column_stack([c%g.w,-(c//g.w)])*.03
    d,_=cKDTree(q(np.concatenate([A,B])[::50])).query(q(o),distance_upper_bound=40); return A,B,o[np.isfinite(d)]
def spread(g,c,n,rng):
    """Farthest-point picking from a random 20,000 of the start cells."""
    c=rng.choice(c,min(20000,c.size),replace=False); X=np.column_stack([c%g.w,c//g.w])*.03; i=[int(rng.integers(c.size))]; d=np.hypot(*(X-X[i[0]]).T)
    while len(i)<n: j=int(np.argmax(d)); i.append(j); d=np.minimum(d,np.hypot(*(X-X[j]).T))
    return c[i]
def lonlat(g,r):
    """Place of the push: the point of the route reached after 1 km."""
    from pyproj import Transformer
    h=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(r[:,:2],axis=0).T))]); k=min(int(np.searchsorted(h,1000)),len(h)-1); T=Transformer.from_crs("EPSG:32645","EPSG:4326",always_xy=True); return T.transform(g.T.c+r[k,0]+15,g.T.f+r[k,1]-15)
NAMES=["KKN","EVN","SHL"]
def library(g,cells,Q,names=NAMES):
    S=np.zeros((len(cells)*len(VERS),3*len(names),NT+PRE),np.float32); LL=[]; peak=[]
    for i,c in enumerate(cells):
        for j,((a,b,x),(V,rel)) in enumerate(VERS):
            _,r=way(g,c,V); ll=lonlat(g,r) if j==0 else ll; F,_,v=force(r,V,a,b,x,rel); S[i*len(VERS)+j]=Q.seis(F/(RHO*V)*1e11,*ll,names); peak.append((V,np.linalg.norm(F,axis=1).max(),v.max()))
        LL.append(ll)
    return S,np.array(LL),np.array(peak)                      # seismograms for a mass of 1e11 kg
def slides(g,cells,rng,stages=False):
    n=len(cells); return dict(cell=cells,V=np.exp(rng.uniform(np.log(5e6),np.log(2e8),n)),pn=rng.uniform(9,17,n),pf=rng.uniform(2,6,n),lx=rng.uniform(3,4.5,n),rel=rng.uniform(10,45,n),model=rng.choice(["thin_slow","thick_fast","slow_top","ak135"],n),off=rng.integers(-10,11,n),st2=rng.uniform(30,60,n),f2=rng.uniform(.5,2,n))
def make(g,E,Q,names,stages=False):
    out=[]; inf=[]
    for i,c in enumerate(E["cell"]):
        _,r=way(g,c,E["V"][i]); F,x,v=force(r,E["V"][i],E["pn"][i],E["pf"][i],E["lx"][i],E["rel"][i]); ll=lonlat(g,r)
        if stages: k=int(E["st2"][i]); a=E["f2"][i]/(1+E["f2"][i]); F=F*(1-a)+a*np.vstack([np.zeros((k,3)),F[:-k]])
        out.append(Q.seis(F,*ll,names,E["model"][i])); inf.append((*ll,np.linalg.norm(F,axis=1).max(),v.max(),x[-1],x[min(180,x.size-1)]))
    return np.array(out,np.float32),np.array(inf)
def noisy(Sg,Ns,rng,names,zero=False):
    d=np.empty_like(Sg,dtype=np.float64); sg=np.empty(Sg.shape[:2])
    for i in range(len(Sg)):
        n,s=Ns.draw(rng,names); d[i]=(0 if zero else Sg[i]*np.exp(rng.normal(0,.15,Sg.shape[1]))[:,None])+n; sg[i]=s
    return d,sg
def judge(d,sg,off,S,comp,nr,keep=False):
    """Best version per route for each slide and time."""
    nv=len(VERS); n=len(d); Sc=np.ascontiguousarray(S[:,comp]).astype(np.float32); M=np.empty((n,nr,TIMES.size),np.float32); A=np.empty_like(M)
    for i in range(n):
        m,a,_=match(np.ascontiguousarray(d[i][comp]),sg[i][comp],Sc,TIMES,SHIFTS+int(off[i]),PRE); m=m.reshape(nr,nv,-1); k=m.argmin(1); M[i]=np.take_along_axis(m,k[:,None],1)[:,0]; A[i]=np.take_along_axis(a.reshape(nr,nv,-1),k[:,None],1)[:,0]
    return M,A
def wilson(k,n,z=1.96): p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return c-h,c+h
if __name__=="__main__":
    t=time.time(); g=Grid(FN); Q=Quake()
    if sys.argv[1]=="lib":
        rng=np.random.default_rng(5); A,B,O=start_cells(g); print("start cells",A.size,B.size,O.size)
        L=np.concatenate([spread(g,A,NL,rng),spread(g,B,NL,rng),spread(g,O,NL,rng)]); S,ll,pk=library(g,L,Q); print("library",S.shape,round(time.time()-t),flush=True)
        E={"main":slides(g,np.concatenate([rng.choice(A,NE),rng.choice(B,NE)]),rng),"other":slides(g,rng.choice(O,NE),rng)}
        pickle.dump(dict(cells=L,S=S,ll=ll,peak=pk,E=E,side=np.array([side(g,c) for c in L]),valley=np.repeat([0,1,2],NL),eside={k:np.array([side(g,c) for c in v["cell"]]) for k,v in E.items()}),open(C+"/lib.pkl","wb"),protocol=4)
        for V in (8e6,3e7,1.2e8): q=pk[pk[:,0]==V]; print("V",V,"mass kg",V*RHO,"peak push N 10/50/90%",np.percentile(q[:,1],[10,50,90]).round(-9),"mass/push",np.median(V*RHO/q[:,1]).round(2),"top speed",np.percentile(q[:,2],[10,50,90]).round(0))
        print("DONE lib",round(time.time()-t)); sys.exit()
    Z=pickle.load(open(C+"/lib.pkl","rb")); Ns=Noise(); print("noise hours common",len(Ns.common),"KKN",len(Ns.kkn),flush=True); val=Z["valley"]; two=val<2; S2=Z["S"][np.repeat(two,len(VERS))]; nr=int(two.sum())
    E=Z["E"]["main"]; true=np.repeat([0,1],NE); R={}; rng=np.random.default_rng(77)
    G,info=make(g,E,Q,NAMES); d,sg=noisy(G,Ns,rng,NAMES); print("signals",round(time.time()-t),flush=True)
    print("signal/noise (rms to 180 s over noise) median by component",np.median(G[:,:,PRE:PRE+180].std(2)/sg,0).round(1))
    MAIN=[0,1,3,4,5,6,7,8]; conf={"main: KKN up+north, EVN, SHL":MAIN,"KKN up+north alone":[0,1],"KKN three components alone":[0,1,2],"KKN three comp., EVN, SHL":list(range(9)),"KKN up+north, SHL (no EVN)":[0,1,6,7,8],"KKN up+north, EVN":[0,1,3,4,5]}
    def report(n,M,tr,v=val[two]):
        top=M.argmin(1); ok=v[top]==tr[:,None]; print(n,[f"{x:.3f}" for x in ok.mean(0)],"CI180",[round(float(x),3) for x in wilson(ok[:,3].sum(),len(ok))],round(time.time()-t),flush=True); return ok
    # code checks first
    i=rng.choice(nr*len(VERS),200); dk=S2[i].astype(float); M,_=judge(dk,np.full((200,9),1e-12),np.zeros(200),S2,MAIN,nr); report("K1 no noise, true route in library",M,val[two][i//len(VERS)]); print("   route itself right at 300 s",(M.argmin(1)[:,4]==i//len(VERS)).mean())
    d0,s0=noisy(G,Ns,rng,NAMES,zero=True); M,_=judge(d0,s0,E["off"],S2,MAIN,nr); report("K2 noise only",M,true); R["K2"]=M
    print("   share answered Trishuli",(val[two][M.argmin(1)]==0).mean(0).round(2))
    for n,c in conf.items(): M,A=judge(d,sg,E["off"],S2,c,nr); report(n,M,true); R[n]=(M,A)
    G2,_=make(g,E,Q,NAMES,True); d2,sg2=noisy(G2,Ns,rng,NAMES); M,_=judge(d2,sg2,E["off"],S2,MAIN,nr); report("two-stage slides",M,true); R["two-stage"]=M
    Eo=Z["E"]["other"]; Go,io=make(g,Eo,Q,NAMES); do,so=noisy(Go,Ns,rng,NAMES); dd=np.concatenate([d,do]); ss=np.concatenate([sg,so]); oo=np.concatenate([E["off"],Eo["off"]]); M,_=judge(dd,ss,oo,Z["S"],MAIN,3*NL); report("three-way with neighbour basins",M,np.concatenate([true,np.full(NE,2)]),val); R["three-way"]=M
    pickle.dump(dict(R=R,info=info,iother=io,true=true,sg=sg,snr=(G[:,:,PRE:PRE+180].std(2)/sg)),open(C+"/paper.pkl","wb"),protocol=4); print("DONE test",round(time.time()-t))
