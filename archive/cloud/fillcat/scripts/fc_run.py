"""fillcat main run for one block. usage: fc_run.py BLOCK
A) score maps (true and sign-reversed) for every look and for all years / up to 2019 / from 2020;  B) joint thresholds from the reversed maps;
C) flags;  D) planted tests, put into the REVERSED data, judged with those thresholds;  E) one phasor per pair for every unit (speeds)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,pickle,time
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ[k]='1'
import numpy as np; from scipy import ndimage as ndi; import fc_core as F; from fc_core import m,fm
RG=[1.,.8,.65,.5,.4,.3,.25,.2,.15,.1,.07,.05,.03,0.]; NSITE=240; KNN=40; S8=np.ones((3,3))
FBUD=.2                                                        # share of the 1 per 100 km2 kept for the fast detector
def clmask(q): return m.clusters(q)[0]>0
def thresholds(maps,srch,km2,budget):
    """maps: {key: reversed score map (block frame)}; one common rate r for all maps, the largest r whose UNION of reversed clusters stays within the budget."""
    TH={r:{k:m.thr_for(v,srch[k],km2,r) if (srch[k]&(v>-1e8)).sum()>=10 else 9e9 for k,v in maps.items()} for r in RG}
    for r in RG:
        u=np.zeros(next(iter(maps.values())).shape,bool)
        for k,v in maps.items(): u|=clmask(srch[k]&(v>=TH[r][k]))
        n=m.clusters(u)[1]
        if n<=budget*km2/100: return r,TH[r],n
    return r,TH[r],n
# ---------- planted motion, local ----------
def footprint(R,y,x,A,rng):
    """Shape of mlcore.plants: ellipse of random axis ratio along the slope, irregular tapered edge."""
    e=np.exp(rng.uniform(0,np.log(2.5))); a=np.sqrt(A/np.pi*e)*1000; b=np.sqrt(A/np.pi/e)*1000; q=int(3+2*a/R.px); H,W=R.h.shape; Y=slice(max(0,y-q),min(H,y+q+1)); X=slice(max(0,x-q),min(W,x+q+1)); yy,xx=np.mgrid[Y,X]
    ex=(xx-x)*R.px; ny=-(yy-y)*R.py; dh=np.hypot(R.dx[y,x],R.dy[y,x]); ux,uy=R.dx[y,x]/dh,R.dy[y,x]/dh; rr=np.hypot((ex*ux+ny*uy)/a,(-ex*uy+ny*ux)/b); nz=m.G(rng.normal(size=rr.shape),1.5); nz=nz/(nz.std()+1e-6)*.12
    p=np.clip((1.12-rr-nz)/.24,0,1).astype('f4'); ys,xs=np.where(p>.02)
    if len(ys)==0: return None
    s=(slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1)); return slice(Y.start+s[0].start,Y.start+s[0].stop),slice(X.start+s[1].start,X.start+s[1].stop),p[s]
_g=np.exp(-np.arange(-60,61)**2/(2*15.**2)); _g/=_g.sum()
def kern(a,b): d=np.subtract.outer(np.arange(a.start,a.stop),np.arange(b.start,b.stop)); return np.where(abs(d)<=60,_g[np.clip(d+60,0,120)],0).astype('f4')
def plant_hits(R,base,wt,w1r,Sr,Cr,srch,thr,fp,rate,rng):
    """Plant `rate` cm/yr downslope in the reversed stack, recompute everything within reach, apply the thresholds. base: {(run,meth): reversed map}. Returns {run: found}."""
    PY,PX,p=fp; H,W=R.h.shape; Y=slice(max(0,PY.start-9),min(H,PY.stop+9)); X=slice(max(0,PX.start-9),min(W,PX.stop+9)); c0=R.c[:,PY,PX]
    f=-m.K4*R.sens[PY,PX]*p*rate; ph=R.dt[:,None,None]*f[None]; gy,gx=np.gradient(f) if min(f.shape)>1 else (f*0,f*0)                      # from here to c1: the lines of mlcore.add
    gam=np.abs(np.sinc(R.dt[:,None,None]*gx/(2*np.pi))*np.sinc(R.dt[:,None,None]*gy/(2*np.pi))); cc=np.clip(c0,.02,.98); c1=cc*np.clip(gam,.02,1); sd=np.sqrt(np.maximum((1/c1**2-1)-(1/cc**2-1),0)/20)
    nz=np.clip(rng.normal(size=ph.shape)*sd,-np.pi,np.pi); c1=np.where(c0>0,c1,0); wo=wt[:,PY,PX]; wn=np.where(wo>0,c1**2,0).astype('f4'); a=w1r[:,PY,PX]; an=(a+ph+nz).astype('f4')
    dz=wn*np.exp(1j*an)-wo*np.exp(1j*a); KY=kern(Y,PY); KX=kern(X,PX); D=KY@dz@KX.T; S=Sr[:,Y,X]+D.imag; C=Cr[:,Y,X]+D.real
    iy,ix=slice(PY.start-Y.start,PY.stop-Y.start),slice(PX.start-X.start,PX.stop-X.start); W1=w1r[:,Y,X].copy(); W1[:,iy,ix]=an; Wt=wt[:,Y,X].copy(); Wt[:,iy,ix]=wn; r=W1-np.arctan2(S,C); f2=(-np.arctan2(np.sin(r),np.cos(r))*R.sg[Y,X]).astype('f4')
    o=F.sums(f2,Wt,R.dt,R.sh,R.per); Z=(slice(max(0,Y.start-15),min(H,Y.stop+15)),slice(max(0,X.start-15),min(W,X.stop+15))); big=np.zeros((Z[0].stop-Z[0].start,Z[1].stop-Z[1].start),bool); big[PY.start-Z[0].start:PY.stop-Z[0].start,PX.start-Z[1].start:PX.stop-Z[1].start]=p>.5
    res={}
    for run in F.RUNS:
        sc,_,_,_=F.scoremaps(R,o,run,R.sens[Y,X]); hit=False
        for me in ('S1','S2'):
            t=thr[run].get(me,9e9)
            if t>8e9: continue
            M=base[run,me][Z].copy(); iv=(slice(4 if Y.start>0 else 0,-4 if Y.stop<H else None),slice(4 if X.start>0 else 0,-4 if X.stop<W else None)); yy=np.arange(Y.start,Y.stop)[iv[0]]-Z[0].start; xx=np.arange(X.start,X.stop)[iv[1]]-Z[1].start
            M[yy[0]:yy[-1]+1,xx[0]:xx[-1]+1]=sc[me][iv]; l,n=m.clusters(srch[Z]&(M>=t)); need=min(4,.25*big.sum()); g=ndi.binary_dilation(big,S8,2); sz=np.bincount(l.ravel(),minlength=n+1)      # rule of mlcore.hits
            for i in np.unique(l[big]):
                if i and (l[big]==i).sum()>=need and (l[g]==i).sum()>=.2*sz[i]: hit=True; break
            if hit: break
        res[run]=hit
    return res
def main(bn):
    b=[x for x in F.BLOCKS if x[0]==bn][0]; G,ids=F.grid(); have=[f for v in F.TRACKS.values() for f in v if os.path.exists(f'{F.P}ifg/{f}/align.json')]; PC=F.pieces(b,G,have); y0,y1,x0,x1=F.ext(b); g=G[y0:y1,x0:x1]; W=F.wc(); t0=time.time(); log=lambda *a: print(bn,*a,round(time.time()-t0),'s',flush=True)
    true={};rev={};srch={};fast={};info={};TMP=f'{F.P}{F.TAG}tmp_{bn}'; os.makedirs(TMP,exist_ok=True); geo={}
    # ---- A
    for i,(t,f,mask) in enumerate(PC):
        R=F.region(f,b,mask,W); L=f'{t}_{f[5:10]}'; sr=R.sr&R.core&(g>0); srch[L]=sr
        fr,wt,w1,S,C=F.reference(R,R.w,R.c); o=F.sums(fr,wt,R.dt,R.sh,R.per)
        for run in F.RUNS:
            a,r,v1,v2=F.scoremaps(R,o,run,R.sens)
            for me in a: true[L,run,me]=a[me]; rev[L,run,me]=r[me]
            geo[L,run]=(v1,v2)
        for q,Ts in F.FAST.items():
            for T in Ts:
                w=F.win(R,T)
                if w is None: continue
                s,v=F.fastmap(w); fast[L,q,T]=(np.where(v>0,s,-9e9).astype('f4'),np.where(v<0,s,-9e9).astype('f4'),w.el&R.core&(g>0),v)
        info[L]=dict(track=t,frame=f,pairs=len(R.pairs),p1=int((R.per==1).sum()),p2=int((R.per==2).sum()),short1=int(((R.per==1)&R.sh).sum()),short2=int(((R.per==2)&R.sh).sum()),first=min(p[:8] for p in R.pairs),last=max(p[9:] for p in R.pairs),searched_km2=float(sr.sum()*R.px*R.py/1e6))
        geo[L]=dict(sens=R.sens,coh=R.coh,cov=R.cov,ok=R.ok,has=R.has,ice=R.ice,vis=R.vis,slope=R.slope,layover=R.layover,shadow=R.shadow,h=R.h,px=R.px,py=R.py,sg=R.sg)
        for nme,a in (('f',fr),('wt',wt),('w1',w1),('S',S),('C',C)): np.save(f'{TMP}/{L}_{nme}.npy',a)
        log('A',L,len(R.pairs),'pairs'); del fr,wt,w1,S,C,o,R
    # ---- B
    Ls=list(info); pxkm=geo[Ls[0]]['px']*geo[Ls[0]]['py']/1e6; anys=np.any([srch[L] for L in Ls],0); km2=anys.sum()*pxkm; TH={};flag={};tab={}
    for run in F.RUNS:
        qs=(1,2) if run=='all' else ((1,) if run=='p1' else (2,)); fk=[k for k in fast if k[1] in qs]
        fr_,ft,fn=thresholds({k:fast[k][1] for k in fk},{k:fast[k][2] for k in fk},km2,F.BUDGET*FBUD) if fk else (0,{},0); ft={k:max(v,1.) for k,v in ft.items()}     # floor 1: at least one half of the detector at its own noise level
        sr_,st,sn=thresholds({(L,me):rev[L,run,me] for L in Ls for me in ('S1','S2')},{(L,me):srch[L] for L in Ls for me in ('S1','S2')},km2,F.BUDGET*(1-FBUD)); st={k:max(v,1e-3) for k,v in st.items()}; TH[run]=(st,ft)
        for sgn,src in (('down',true),('up',rev)):
            for L in Ls:
                a={me:clmask(srch[L]&(src[L,run,me]>=st[L,me])) for me in ('S1','S2')}; a['F']=np.zeros_like(anys)
                for k in fk:
                    if k[0]==L: a['F']|=clmask(fast[k][2]&(fast[k][0 if sgn=='down' else 1]>=ft[k]))
                flag[run,sgn,L]=a
        U=lambda s,ms:np.any([flag[run,s,L][me] for L in Ls for me in ms],0)
        tab[run]=dict(block=bn,run=run,searched_km2=float(km2),rate_slow=sr_,rate_fast=fr_,reversed_clusters_slow=sn,reversed_clusters_fast=fn,reversed_per100=float(m.clusters(U('up',('S1','S2','F')))[1]/km2*100),down_clusters=m.clusters(U('down',('S1','S2','F')))[1],down_per100=float(m.clusters(U('down',('S1','S2','F')))[1]/km2*100),
            flagged_share=float(U('down',('S1','S2','F')).sum()/max(anys.sum(),1)),flagged_share_slow=float(U('down',('S1','S2')).sum()/max(anys.sum(),1)),flagged_share_fast=float(U('down',('F',)).sum()/max(anys.sum(),1)),reversed_share=float(U('up',('S1','S2','F')).sum()/max(anys.sum(),1)),thr_slow={f'{a}|{c}':v for (a,c),v in st.items()},thr_fast={'|'.join(map(str,k)):v for k,v in ft.items()},looks={L:dict(searched_km2=info[L]['searched_km2'],flagged_share=float(np.any([flag[run,'down',L][me] for me in ('S1','S2')],0).sum()/max(srch[L].sum(),1)),reversed_share=float(np.any([flag[run,'up',L][me] for me in ('S1','S2')],0).sum()/max(srch[L].sum(),1))) for L in Ls})
    pickle.dump(dict(tab=tab,info=info),open(f'{F.P}{F.TAG}out/{bn}_tab.pkl','wb')); log('B done')
    # ---- C/D/E
    rng=np.random.default_rng(20261224+F.BLOCKS.index(b)); plants=[]; phas={}; fplants=[]
    un=np.unique(g[(g>0)&np.pad(np.ones((b[2]-b[1],b[4]-b[3]),bool),((b[1]-y0,y1-b[2]),(b[3]-x0,x1-b[4])))])
    for i,(t,f,mask) in enumerate(PC):
        R=F.region(f,b,mask,W); L=f'{t}_{f[5:10]}'; fr,wt,w1,S,C=[np.load(f'{TMP}/{L}_{n}.npy',mmap_mode='r' if n!='f' else None) for n in ('f','wt','w1','S','C')]; sr=srch[L]
        base={(run,me):rev[L,run,me] for run in F.RUNS for me in ('S1','S2')}; thr={run:{me:TH[run][0][L,me] for me in ('S1','S2')} for run in F.RUNS}
        w1r=-np.asarray(w1); Sr=-np.asarray(S); C=np.asarray(C); wt=np.asarray(wt)
        cand=np.argwhere(sr&(R.slope>=15)); cand=cand[(cand[:,0]>=12)&(cand[:,1]>=12)&(cand[:,0]<sr.shape[0]-12)&(cand[:,1]<sr.shape[1]-12)]
        if len(cand)>200:
            for s in range(NSITE):
                y,x=cand[rng.integers(len(cand))]
                for A in F.AREAS:
                    fp=footprint(R,y,x,A,rng)
                    if fp is None or (fp[2]>.5).sum()<3: continue
                    q=fp[2]>.5; k=q&sr[fp[0],fp[1]]; se=float(abs(R.sens[fp[0],fp[1]])[k].mean()) if k.any() else 0.; co=float(R.coh[fp[0],fp[1]][k].mean()) if k.any() else 0.
                    for v in F.RATES: h=plant_hits(R,base,wt,w1r,Sr,C,sr,thr,fp,v,rng); plants.append((L,s,A,v,float(q.sum()*R.px*R.py/1e6),float(k.sum()/q.sum()),se,co,h['all'],h['p1'],h['p2'],int(y),int(x)))
        # unit phasors: whole searched part, and the flagged part, of every unit
        for nme,M in (('unit',sr),('flag',np.any([flag[run,'down',L][me] for run in F.RUNS for me in ('S1','S2')],0)),('up',np.any([flag[run,'up',L][me] for run in F.RUNS for me in ('S1','S2')],0))):
            lab=np.where(M,g,0).ravel(); ix=np.flatnonzero(lab); k=np.unique(lab[ix]); pos=np.searchsorted(k,lab[ix]); Z=np.zeros((len(R.pairs),len(k)),'c8')
            for j in range(len(R.pairs)): a=wt[j].ravel()[ix]; p=np.asarray(fr[j]).ravel()[ix]; Z[j]=np.bincount(pos,a*np.cos(p),len(k))+1j*np.bincount(pos,a*np.sin(p),len(k))
            wq=np.stack([np.bincount(pos,wt[j].ravel()[ix],len(k)) for j in range(len(R.pairs))]) if len(k) else np.zeros((len(R.pairs),0)); phas[L,nme]=dict(units=k,Z=Z,W=wq.astype('f4'),n=np.bincount(pos,minlength=len(k)),sens=np.bincount(pos,abs(R.sens).ravel()[ix],len(k))/np.maximum(np.bincount(pos,minlength=len(k)),1),sg=np.bincount(pos,R.sg.ravel()[ix],len(k)))
        phas[L,'pairs']=(R.pairs,R.per.tolist())
        # fast detector: planted tests in one window per period
        for q in (1,2):
            ks=[k for k in fast if k[0]==L and k[1]==q]
            if not ks: continue
            k=ks[-1]; w=F.win(R,k[2]); ce=np.argwhere(w.el&R.core); th=TH['all'][1].get(k,9e9); it=[]
            for _ in range(3000):
                if len(it)>=30 or len(ce)<500: break
                cy,cx=ce[rng.integers(len(ce))]
                if cy<22 or cx<22 or cy>w.H-23 or cx>w.W-23 or any(np.hypot((cy-j[0])*w.py,(cx-j[1])*w.px)<3500 for j in it): continue
                A,v=[(a,r) for a in (.5,1.) for r in (50,100,300,1000)][len(it)%8]; ys,xs,s_,_,_=fm.shape_patch(w,cy,cx,A,'block',osf=1)
                if (w.el[ys,xs]&(s_>.25)).sum()<.5*(s_>.25).sum(): continue
                it.append((int(cy),int(cx),A,v/100*float(abs(w.sens[cy,cx])),'block',v))
            if it:
                S_,foot=fm.plant(w,[j[:5] for j in it],rng); s_,v_=F.fastmap(w,S_); d=np.where(v_>0,s_,-9e9)
                for j,h1,h0,ha in zip(it,fm.hit(w,d,foot),fm.hit(w,fast[k][0],foot),fm.hit(w,s_,foot)): fplants.append((L,k[2],j[2],j[5],h1>=th,h0>=th,ha>=th))
        log('D',L,len(plants)); del fr,wt,w1,S,C,w1r,Sr,R
    pickle.dump(dict(block=b,ext=(y0,y1,x0,x1),info=info,tab=tab,TH=TH,flag=flag,srch=srch,geo=geo,plants=plants,fplants=fplants,phas=phas,fast_el={k:v[2] for k,v in fast.items()},units=un,secs=time.time()-t0),open(f'{F.P}{F.TAG}out/{bn}.pkl','wb'))
    import shutil; shutil.rmtree(TMP); log('DONE')
if __name__=='__main__': os.makedirs(F.P+F.TAG+'out',exist_ok=True); main(sys.argv[1])
