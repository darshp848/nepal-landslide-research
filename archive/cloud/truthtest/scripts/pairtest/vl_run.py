"""Pair-length test, one block. usage: pt_run.py BLOCK. Writes one summed phasor per pair for (a) flagged pixels of flagged units, (b) equal patches of matched quiet units, (c) planted, found motion in sign-reversed and in random-sign data."""
import os,sys; sys.path.insert(0,'./work/fc/code')
import json,pickle,time
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ[k]='1'
import numpy as np; from scipy import ndimage as ndi; import fc_core as F, fc_run as X; from fc_core import m
RT=(2,3,4,5,6,8,10,14,20); AR=(.1,.25,.5,1.); NS=int(os.environ.get('PT_SITES','40')); S8=np.ones((3,3))
def extra(f,b,mask):
    A=json.load(open(f'{F.P}pt/vl/align_{f}.json')); L_=json.load(open(f'{F.P}pt/align_{f}.json')); A.update({p:v for p,v in L_.items() if F.fm.days(p)>=72}); ps=sorted(A); y0,y1,x0,x1=F.ext(b); HS=(y1-y0,x1-x0); w=np.zeros((len(ps),)+HS,'f4'); c=np.zeros((len(ps),)+HS,'f4')
    def cut(a,sh): i,j=sh; o=np.zeros(HS,a.dtype); ya,yb=max(0,y0-i),min(F.HH,y1-i); xa,xb=max(0,x0-j),min(F.WW,x1-j); o[ya+i-y0:yb+i-y0,xa+j-x0:xb+j-x0]=a[ya:yb,xa:xb]; return o
    for k,p in enumerate(ps):
        z=np.load(f'{F.P}ifg/{f}/{p}.npz'); q=cut(z['w'],A[p][1]); v=(q!=0)&mask; w[k]=np.where(mask,q,0).astype('f4')/9000; c[k]=np.where(v,cut(z['c'],A[p][0]),0).astype('f4')/255
    return ps,w,c
def phasor(f,wt,M):
    ys,xs=np.nonzero(M); a=wt[:,ys,xs]; p=f[:,ys,xs]; return (a*np.exp(1j*p)).sum(1).astype('c8'),a.sum(1).astype('f4')
def plant(R,K,dt,sgn,base,wt,w1,S,C,c,srch,thr,fp,rate,rng):
    """fc_run.plant_hits with (i) every pair, long ones too, (ii) the sign vector sgn, (iii) the found pixels' phasors given back. Detection: first K pairs only."""
    PY,PX,p=fp; H,W=R.h.shape; Y=slice(max(0,PY.start-9),min(H,PY.stop+9)); X_=slice(max(0,PX.start-9),min(W,PX.stop+9)); c0=c[:,PY,PX]; s=sgn[:,None,None]
    f=-m.K4*R.sens[PY,PX]*p*rate; ph=dt[:,None,None]*f[None]; gy,gx=np.gradient(f)
    gam=np.abs(np.sinc(dt[:,None,None]*gx/(2*np.pi))*np.sinc(dt[:,None,None]*gy/(2*np.pi))); cc=np.clip(c0,.02,.98); c1=cc*np.clip(gam,.02,1); sd=np.sqrt(np.maximum((1/c1**2-1)-(1/cc**2-1),0)/20)
    nz=np.clip(rng.normal(size=ph.shape)*sd,-np.pi,np.pi); c1=np.where(c0>0,c1,0); wo=wt[:,PY,PX]; wn=np.where(wo>0,c1**2,0).astype('f4'); a=s*w1[:,PY,PX]; an=(a+ph+nz).astype('f4')
    dz=wn*np.exp(1j*an)-wo*np.exp(1j*a); D=X.kern(Y,PY)@dz@X.kern(X_,PX).T; Sn=s*S[:,Y,X_]+D.imag; Cn=C[:,Y,X_]+D.real; iy,ix=slice(PY.start-Y.start,PY.stop-Y.start),slice(PX.start-X_.start,PX.stop-X_.start)
    W1=s*w1[:,Y,X_]; W1[:,iy,ix]=an; Wt=wt[:,Y,X_].copy(); Wt[:,iy,ix]=wn; r=W1-np.arctan2(Sn,Cn); f2=(-np.arctan2(np.sin(r),np.cos(r))*R.sg[Y,X_]).astype('f4')
    sc=F.scoremaps(R,F.sums(f2[:K],Wt[:K],dt[:K],R.sh,R.per),'all',R.sens[Y,X_])[0]; Z=(slice(max(0,Y.start-15),min(H,Y.stop+15)),slice(max(0,X_.start-15),min(W,X_.stop+15))); big=np.zeros((Z[0].stop-Z[0].start,Z[1].stop-Z[1].start),bool); big[PY.start-Z[0].start:PY.stop-Z[0].start,PX.start-Z[1].start:PX.stop-Z[1].start]=p>.5; found=np.zeros_like(big)
    for me in ('S1','S2'):
        t=thr[me]
        if t>8e9: continue
        M=base[me][Z].copy(); iv=(slice(4 if Y.start>0 else 0,-4 if Y.stop<H else None),slice(4 if X_.start>0 else 0,-4 if X_.stop<W else None)); yy=np.arange(Y.start,Y.stop)[iv[0]]-Z[0].start; xx=np.arange(X_.start,X_.stop)[iv[1]]-Z[1].start
        M[yy[0]:yy[-1]+1,xx[0]:xx[-1]+1]=sc[me][iv]; l,n=m.clusters(srch[Z]&(M>=t)); need=min(4,.25*big.sum()); g=ndi.binary_dilation(big,S8,2); sz=np.bincount(l.ravel(),minlength=n+1)
        for i in np.unique(l[big]):
            if i and (l[big]==i).sum()>=need and (l[g]==i).sum()>=.2*sz[i]: found|=l==i
    q=found[Y.start-Z[0].start:Y.stop-Z[0].start,X_.start-Z[1].start:X_.stop-Z[1].start]
    if q.sum()<4: return None
    z,w_=phasor(f2,Wt,q); return z,w_,int(q.sum()),float(abs(R.sens[Y,X_])[q].mean()),float(R.coh[Y,X_][q].mean())
def main(bn):
    b=[x for x in F.BLOCKS if x[0]==bn][0]; G,ids=F.grid(); y0,y1,x0,x1=F.ext(b); g=G[y0:y1,x0:x1]; W=F.wc(); O=pickle.load(open(f'{F.P}out/{bn}.pkl','rb')); QT=pickle.load(open(F.P+'pt/quiet.pkl','rb')); PC=F.pieces(b,G); t0=time.time(); res=[]; core=np.zeros(g.shape,bool); core[b[1]-y0:b[2]-y0,b[3]-x0:b[4]-x0]=True
    for t,f,mask in PC:
        L=f'{t}_{f[5:10]}'
        if L not in O['info']: continue
        R=F.region(f,b,mask,W); K=len(R.pairs); ps,w2,c2=extra(f,b,mask); A=list(F.reference(R,R.w,R.c)); R.w=None; R.valid=None; B=list(F.reference(R,w2,c2)); del w2; Q=[]
        while A: Q.append(np.concatenate([A.pop(0),B.pop(0)]))          # one by one: memory
        fa,wt,w1,S,C=Q; del Q; c=np.concatenate([R.c,c2]); pairs=R.pairs+ps; dt=np.concatenate([R.dt,np.array([m.yr(p[9:])-m.yr(p[:8]) for p in ps],'f4')]); del c2
        sr=O['srch'][L]; thr={me:O['TH']['all'][0][L,me] for me in ('S1','S2')}; fl=np.any([O['flag']['all','down',L][me] for me in ('S1','S2')],0); o=F.sums(fa[:K],wt[:K],R.dt,R.sh,R.per); dn,rv,_,_=F.scoremaps(R,o,'all',R.sens)
        chk=np.any([X.clmask(sr&(dn[me]>=thr[me])) for me in ('S1','S2')],0); out=dict(block=bn,track=t,frame=f,L=L,pairs=pairs,K=K,flag_px=int(fl.sum()),flag_px_rebuilt=int(chk.sum()),flag_px_both=int((chk&fl).sum()),flag=[],quiet=[],rev=[],rand=[]); ab=abs(R.sens)
        for u in np.unique(g[fl&(g>0)]): M=fl&(g==u); z,w_=phasor(fa,wt,M); out['flag'].append((int(u)-1,z,w_,int(M.sum()),float(ab[M].mean()),float(R.coh[M].mean()),float(R.sg[M].sum())))
        for (fu,qu,n) in QT.get((bn,f),[]):
            yy,xx=np.nonzero(sr&(g==qu+1));
            if len(yy)<n: continue
            i=np.random.default_rng(fu*7+qu).integers(len(yy)); k=np.argsort((yy-yy[i])**2+(xx-xx[i])**2,kind='stable')[:n]; M=np.zeros(g.shape,bool); M[yy[k],xx[k]]=True; z,w_=phasor(fa,wt,M); out['quiet'].append((int(fu),int(qu),z,w_,int(n),float(ab[M].mean()),float(R.coh[M].mean())))
        rng=np.random.default_rng(777+F.BLOCKS.index(b)*10+len(res)); cand=np.argwhere(sr&(R.slope>=15)); cand=cand[(cand[:,0]>=12)&(cand[:,1]>=12)&(cand[:,0]<g.shape[0]-12)&(cand[:,1]<g.shape[1]-12)]
        if len(cand)>200 and fl.any():
            s2=rng.choice([-1.,1.],len(pairs)).astype('f4'); od=F.sums(fa[:K]*s2[:K,None,None],wt[:K],R.dt,R.sh,R.per); rb=F.scoremaps(R,od,'all',R.sens)[0]
            for mode,sg,base in (('rev',-np.ones(len(pairs),'f4'),rv),('rand',s2,rb)):
                for _ in range(NS):
                    y,x=cand[rng.integers(len(cand))]
                    for Ar in AR:
                        fp=X.footprint(R,y,x,Ar,rng)
                        if fp is None or min(fp[2].shape)<2 or (fp[2]>.5).sum()<3: continue
                        for v in rng.choice(RT,4,replace=False):
                            r=plant(R,K,dt,sg,base,wt,w1,S,C,c,sr,thr,fp,float(v),rng); out[mode].append((float(v),Ar)+(r if r else (None,)))
        res.append(out); print(bn,L,'pairs',K,len(pairs),'flag px',out['flag_px'],out['flag_px_rebuilt'],out['flag_px_both'],'units',len(out['flag']),'quiet',len(out['quiet']),'plants',{k:(len(out[k]),sum(r[2] is not None for r in out[k])) for k in ('rev','rand')},round(time.time()-t0),'s',flush=True); del fa,wt,w1,S,C,c,R
    pickle.dump(res,open(f'{F.P}pt/vl/{bn}.pkl','wb')); print(bn,'DONE',flush=True)
if __name__=='__main__': main(sys.argv[1])
