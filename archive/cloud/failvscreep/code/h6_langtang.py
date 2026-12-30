"""Langtang study of track insar, scored twice by the same code: as published, and after moving misplaced pairs back. Prints flagged/reversed clusters, scar mean, rank among same-shape footprints, scar velocity per track."""
import sys,time,os,gc,json,collections; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *; from h4_align import move; import rasterio,geopandas as gpd,pandas as pd; from rasterio.features import rasterize; from concurrent.futures import ThreadPoolExecutor
CA='/root/claude-science-work/claude-042486f3/.cache'; z=np.load(CA+'/geom.npz'); G={k:z[k] for k in ('dem','slope','scar','E','N')}; T0=rasterio.Affine(*z['tr']); H,W=360,410
rgi=gpd.read_file('zip://'+CA+'/rgi15.zip',bbox=(85.2,28.0,85.85,28.6)); G['glac']=rasterize(rgi.geometry,(H,W),transform=T0).astype(bool); Yg,Xg=np.mgrid[0:H,0:W]; c0,r0=~T0*(85.527,28.288); dist=np.hypot((Xg+.5-c0)*98.,(Yg+.5-r0)*110.8)/1000; blank=dist<5; S=Proc(G,98.0,110.8,~blank); scar=G['scar']>.5
WHOLE={'121D_06267_131313':(0,0),'019D_06217_131313':(0,0),'085A_06253_131313':(0,1)}   # terrain fit: only 085A is more than 0.75 pixel off
sy,sx=np.nonzero(scar); oy,ox=int(sy.mean()),int(sx.mean()); ry,rx=sy-oy,sx-ox; fp=lambda a,b:(a+ry,b+rx)
FPc=[]
for cy in range(8,H-8,2):
    for cx in range(8,W-8,2):
        if dist[cy,cx]<=5: continue
        y,x=fp(cy,cx)
        if y.min()<0 or x.min()<0 or y.max()>=H or x.max()>=W: continue
        if G['slope'][y,x].mean()>=30 and 4000<=G['dem'][y,x].mean()<=5700 and G['glac'][y,x].mean()<=.2: FPc.append((cy,cx))
def inv(P,y,w,eps,gamma=.02):
    g=np.isfinite(y)&(w>0); ie={e:i for i,e in enumerate(eps)}; ne=len(eps); t=np.array([yr(e) for e in eps]); i=np.array([ie[P[k][:8]] for k in np.flatnonzero(g)]); j=np.array([ie[P[k][9:]] for k in np.flatnonzero(g)]); wg=w[g]/np.median(w[g]); yy=y[g]; A=np.zeros((ne+2,ne+2));b=np.zeros(ne+2)
    np.add.at(A,(i,i),wg);np.add.at(A,(j,j),wg);np.add.at(A,(i,j),-wg);np.add.at(A,(j,i),-wg);np.add.at(b,j,wg*yy);np.add.at(b,i,-wg*yy); g2=gamma**2;d=np.arange(ne);A[d,d]+=g2;A[d,ne]-=g2*t;A[ne,d]-=g2*t;A[d,ne+1]-=g2;A[ne+1,d]-=g2;A[ne,ne]+=g2*(t@t)+1e-9;A[ne,ne+1]+=g2*t.sum();A[ne+1,ne]+=g2*t.sum();A[ne+1,ne+1]+=g2*ne+1e-9;A[0,0]+=1e-3
    x=np.linalg.solve(A,b); s=np.zeros(ne,bool);s[i]=s[j]=True; return np.polyfit(t[s],x[:ne][s],1)[0]
RES={}
for mode in ('as published','corrected'):
    A={};C={};geo={};V={}
    for f in WHOLE:
        J=json.load(open(f'./work/fvc/work/align_{f}.json')); P=J['P']; u=np.zeros((len(P),H,W),'f4'); c=np.zeros((len(P),H,W),'u1'); w=WHOLE[f]
        def one(i):
            q=np.load(f'{CA}/ifg/{f}/{P[i]}.npz'); a,b=q['unw'],q['cc']
            if mode=='corrected': a=move(a,(J['unw'][i][0]+w[0],J['unw'][i][1]+w[1])); b=move(b,(J['cc'][i][0]+w[0],J['cc'][i][1]+w[1]))
            u[i]=a;c[i]=b
        with ThreadPoolExecutor(2) as ex: list(ex.map(one,range(len(P))))
        cc_s=float(c[:,scar].mean()/255); u,c,ok,P,s1=S.prep(u,c,P); ok,bf,nl=S.loop_mask(u,ok,P); M=S.frame_maps(u,ok,c,P,D('20991231')); A[f]=M['A'];C[f]=M['C']; geo[f]=((z[f+'_lay']<.5)&(z[f+'_sha']<.5),z[f+'_sens']); print(mode,f,'noise rad',round(float(np.nanmedian(s1)),3),'bad loops',round(bf,4),'mean coherence scar',round(cc_s,4),flush=True)
        if f[3]=='D':   # scar mean per pair, inverted (as in the published time series)
            go=geo[f][0]&(abs(geo[f][1])>=.3); ii=[i for i,p in enumerate(P) if days(p)<=96]; y=np.full(len(ii),np.nan); ww=np.zeros(len(ii))
            for n,i in enumerate(ii):
                o=ok[i].astype(bool); a=u[i]-S.local_fit(u[i],o&~G['glac']); v=np.where(o&go,a/geo[f][1]*K,np.nan)[scar]; g=np.isfinite(v)
                if g.sum()>=5: q=(c[i][scar][g]/255.)**2; y[n]=(v[g]*q).sum()/q.sum(); ww[n]=q.sum()
            PP=[P[i] for i in ii]; eps=sorted({e for p in PP for e in p.split('_')}); ie={e:i for i,e in enumerate(eps)}; I=np.array([[ie[p[:8]],ie[p[9:]]] for p in PP]); r=np.random.default_rng(0); v0=inv(PP,y,ww,eps); bo=[]
            for _ in range(200):
                m=np.bincount(r.integers(0,len(eps),len(eps)),minlength=len(eps))
                try: bo.append(inv(PP,y,ww*m[I[:,0]]*m[I[:,1]],eps))
                except Exception: pass
            V[f]=(v0,np.std(bo)); print('   scar velocity',round(v0,2),'+-',round(np.std(bo),2),'95 %',np.percentile(bo,[2.5,97.5]).round(2),'pairs',int(np.isfinite(y).sum()),flush=True)
        del u,c,ok; gc.collect()
    rA,sA,_=S.combine(A,geo); rC,sC,_=S.combine(C,geo); L={s:flag(rA,sA,rC,sC,G['slope'],s) for s in (1,-1)}; lo={s:flag(rA,sA,rC,sC,G['slope'],s,.75) for s in (1,-1)}
    def st(M,a,b): y,x=fp(a,b); q=M[y,x]; g=np.isfinite(q); return g.mean(),(q[g].mean() if g.any() else np.nan)
    f_=np.array([st(rA,a,b) for a,b in FPc]); s0=st(rA,oy,ox); m=f_[f_[:,0]>=.25,1]; w=[1/V[f][1]**2 for f in V]; comb=sum(a*V[f][0] for a,f in zip(w,V))/sum(w)
    RES[mode]=dict(flagged=L[1][1],reversed=L[-1][1],scar_px_flagged=int((L[1][0][scar]>0).sum()),scar_px_measured=int(np.isfinite(rA)[scar].sum()),scar_rate_map=float(s0[1]),higher=int((m>=s0[1]).sum()),controls=len(m),percentile=float((m<s0[1]).mean()*100),velocity=comb,velocity_sd=float(1/np.sqrt(sum(w))),per_track={f[:4]:[float(x) for x in V[f]] for f in V},loose_flagged=lo[1][1],loose_reversed=lo[-1][1],loose_scar_px=int((lo[1][0][scar]>0).sum()),clusters=[[round(float(T0.c+(np.nonzero(L[1][0]==i)[1].mean()+.5)*T0.a),4),round(float(T0.f+(np.nonzero(L[1][0]==i)[0].mean()+.5)*T0.e),4),int((L[1][0]==i).sum())] for i in range(1,L[1][1]+1)]); print({k:v for k,v in RES[mode].items() if k!='clusters'},flush=True)
a,b=[np.array(RES[m]['clusters']) for m in RES]; d=np.hypot((a[:,None,0]-b[None,:,0])*98000,(a[:,None,1]-b[None,:,1])*110800); print('published clusters with a corrected one within 300 m',int((d.min(1)<300).sum()),'of',len(a),'; new ones',int((d.min(0)>=300).sum()))
json.dump(RES,open('./work/fvc/out/langtang_rescore.json','w'),indent=1)
