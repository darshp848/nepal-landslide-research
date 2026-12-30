"""Side table, exploratory: hillsides cut by ridges and valley lines (left, right and head part of each stream link's drainage area, as in Carrara 1991),
set on heights alone. The drainage area that starts a valley line is the value whose middle steep hillside is nearest to 2 km2; no collapse is looked at for that."""
import sys; sys.path.insert(0,'./work/icefoot/code')
from s2_freeze import *; import heapq
from scipy.spatial import cKDTree
RR=90.
def fill_dir(Z):
    """priority flood: every cell learns the neighbour through which water leaves"""
    ny,nx=Z.shape; done=np.zeros(Z.shape,bool); to=np.full(Z.size,-1,np.int64); order=[]; h=[]; F=Z.copy()
    for i in range(ny):
        for j in ((0,nx-1) if 0<i<ny-1 else range(nx)): heapq.heappush(h,(float(Z[i,j]),i*nx+j)); done[i,j]=True
    z=Z.ravel().astype(float); d=done.ravel(); f=z.copy(); nb=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
    while h:
        e,k=heapq.heappop(h); order.append(k); i,j=divmod(k,nx)
        for a,b in nb:
            y,x=i+a,j+b
            if 0<=y<ny and 0<=x<nx:
                q=y*nx+x
                if not d[q]: d[q]=True; f[q]=max(z[q],e+1e-4); heapq.heappush(h,(f[q],q))
    f=f.reshape(ny,nx); return f,np.array(order)
@njit
def d8(f,order):
    ny,nx=f.shape; to=np.full(ny*nx,-1); 
    for k in range(ny*nx):
        i=k//nx; j=k%nx; b=0.; w=-1
        for a in range(-1,2):
            for c in range(-1,2):
                y=i+a; x=j+c
                if (a==0 and c==0) or y<0 or x<0 or y>=ny or x>=nx: continue
                s=(f[i,j]-f[y,x])/math.sqrt(a*a+c*c)
                if s>b: b=s; w=y*nx+x
        to[k]=w
    acc=np.ones(ny*nx)
    for k in order[::-1]:
        if to[k]>=0: acc[to[k]]+=acc[k]
    return to,acc
@njit
def units(to,acc,order,nx,thr):
    n=len(to); st=acc>=thr; up=np.zeros(n,np.int64)
    for k in range(n):
        if st[k] and to[k]>=0: up[to[k]]+=1
    link=np.full(n,-1); m=0
    for k in order:                       # from the outlet upwards
        if not st[k]: continue
        t=to[k]
        if t<0 or up[t]!=1: link[k]=m; m+=1
        else: link[k]=link[t]
    u=np.full(n,-1)
    for k in order:
        if st[k]: u[k]=link[k]*3; continue
        t=to[k]
        if t<0: continue
        if st[t]:
            if up[t]==0: u[k]=link[t]*3+2; continue
            q=to[t] if to[t]>=0 else t; a=q//nx-t//nx; b=q%nx-t%nx; c=k//nx-t//nx; d=k%nx-t%nx; u[k]=link[t]*3+(1 if a*d-b*c>0 else 0)
        else: u[k]=u[t]
    return u
if __name__=='__main__':
    C,G=load_tables(); out=[]; rng=np.random.default_rng(SEED); pooled={}
    for reg in REG:
        g=grid(reg,G); Z=np.load(W/f'Z30_{reg}.npy'); ny,nx=Z.shape[0]//3,Z.shape[1]//3; Z=Z[:ny*3,:nx*3].reshape(ny,3,nx,3).mean((1,3)); f,order=fill_dir(np.nan_to_num(Z,nan=0.)); to,acc=d8(f,order)
        k=G[G.region==reg]; r,c=rc(g,k.lon,k.lat); r,c=np.minimum(r//3,ny-1),np.minimum(c//3,nx-1); cell=r*nx+c; best=None
        for thr in (30,45,60,90,130,180,250,350,500,700,1000,1400):
            u=units(to,acc,order,nx,thr); a=np.bincount(u[u>=0])*RR*RR/1e6; s=np.unique(u[cell]); s=s[s>=0]; md=float(np.median(a[s]))
            if best is None or abs(np.log(md/2))<abs(np.log(best[0]/2)): best=(md,thr,u,a,len(s))
        md,thr,u,a,ns=best; E=C[C.region==reg]; T=E[(E['first']>=pd.Timestamp('2015-01-01'))]; er,ec=rc(g,E.lon,E.lat); E=E.assign(u=u[np.minimum(er//3,ny-1)*nx+np.minimum(ec//3,nx-1)]); T=E.loc[T.index]; ug=u[cell]; xy=np.c_[k.x,k.y]
        def score(ug_,uc_all,uc_t,area):
            h=[];cov=[]
            for (i,e),ue in zip(T.iterrows(),uc_t):
                ev=(E['last']<=e['first'])&(E.id!=e.id); n=np.bincount(uc_all[ev.values&(uc_all>=0)],minlength=len(area)); d=n/np.maximum(area,.05); sg=np.where(ug_>=0,d[ug_],0); se=d[ue] if ue>=0 else 0; has=(sg>0).mean(); cov.append(has)
                if e.slope<30: h.append(0.); continue
                above=(sg>se).mean(); same=(sg==se).mean(); h.append(float(np.clip((.05-above)/max(same,1e-9),0,1)))   # ties share the room that is left
            return np.array(h),np.mean(cov)
        A,cov=score(ug,E.u.values,T.u.values,a); B=[]
        for i,e in T.iterrows():
            ev=E[(E['last']<=e['first'])&(E.id!=e.id)]; dg=near(k.x.values,k.y.values,ev.x.values,ev.y.values); de=near(e.x,e.y,ev.x.values,ev.y.values)[0]; above=(dg<de).mean(); same=(dg==de).mean(); B.append(0. if e.slope<30 else float(above+same<=.05))
        B=np.array(B); RN=[]; steep_a=len(k)*k.cell_km2.iloc[0]; frame=xy
        for _ in range(200):
            m=int(round(ny*nx*RR*RR/1e6/a[a>0].mean())); X0=np.c_[rng.uniform(k.x.min()-3000,k.x.max()+3000,m),rng.uniform(k.y.min()-3000,k.y.max()+3000,m)]; t=cKDTree(X0); area=np.full(m,1.); vol=np.bincount(t.query(np.c_[rng.uniform(k.x.min()-3000,k.x.max()+3000,200000),rng.uniform(k.y.min()-3000,k.y.max()+3000,200000)])[1],minlength=m)/200000*(np.ptp(k.x)+6000)*(np.ptp(k.y)+6000)/1e6
            RN.append(score(t.query(xy)[1],t.query(E[['x','y']].values)[1],t.query(T[['x','y']].values)[1],vol)[0].sum())
        RN=np.array(RN); pooled[reg]=(A.sum(),B.sum(),RN,len(T)); out.append(dict(region=reg,collapses_2015_on=len(T),hillsides=ns,middle_size_km2=md,valley_starts_at_km2=thr*RR*RR/1e6,ground_in_hillsides_that_fell_before=cov,same_hillside=A.sum(),plain_distance=B.sum(),random_pieces=RN.mean(),random_lo=np.percentile(RN,2.5),random_hi=np.percentile(RN,97.5)))
    a=sum(v[0] for v in pooled.values()); b=sum(v[1] for v in pooled.values()); r=sum(v[2] for v in pooled.values()); n=sum(v[3] for v in pooled.values()); out.append(dict(region='all',collapses_2015_on=n,same_hillside=a,plain_distance=b,random_pieces=r.mean(),random_lo=np.percentile(r,2.5),random_hi=np.percentile(r,97.5))); T=pd.DataFrame(out); print(T.round(2).to_string()); T.round(3).to_csv(TB/'side_hillsides.csv',index=False)
