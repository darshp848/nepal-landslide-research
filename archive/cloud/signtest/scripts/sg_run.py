"""signtest, one block: quiet patches by kind of slope, finds per cluster, plants by kind. Follows signtest_rules.txt. usage: sg_run.py BLOCK"""
import sys; sys.path.insert(0,'./work/fc/pt'); sys.path.insert(0,'./work/fc/code')
import time,pickle,numpy as np,pandas as pd,pt_run as T; from pt_run import F,X,m,ndi
def main(bn):
    b=[x for x in F.BLOCKS if x[0]==bn][0]; ib=F.BLOCKS.index(b); G,ids=F.grid(); y0,y1,x0,x1=F.ext(b); g=G[y0:y1,x0:x1]; W=F.wc(); O=pickle.load(open(f'{F.P}out/{bn}.pkl','rb')); U=pd.read_pickle(F.P+'res/units_full.pkl'); t0=time.time(); res=[]
    pu=pd.read_pickle(F.P+'pt/units.pkl'); S=pd.read_csv(F.P+'deliver4/states.csv',usecols=['in_811']).in_811.values; sizes=np.minimum(pu.n[(pu.basis=='72-96 days')&S[pu.unit]].values,20)
    okU=np.r_[False,(U.ice_free&~U.flagged_all).values]; anyf=np.zeros(g.shape,bool)
    for v in O['flag'].values():
        for a in v.values():
            if a is not None: anyf|=np.asarray(a,bool)
    near=ndi.binary_dilation(anyf,np.ones((3,3)),2)
    for li,(t,f,mask) in enumerate(F.pieces(b,G)):
        L=f'{t}_{f[5:10]}'
        if L not in O['info']: continue
        R=F.region(f,b,mask,W); K=len(R.pairs); ps,w2,c2=T.extra(f,b,mask); A=list(F.reference(R,R.w,R.c)); R.w=None; R.valid=None; B=list(F.reference(R,w2,c2)); del w2; Q=[]
        while A: Q.append(np.concatenate([A.pop(0),B.pop(0)]))
        fa,wt,w1,Sn,C=Q; del Q; c=np.concatenate([R.c,c2]); pairs=R.pairs+ps; dt=np.concatenate([R.dt,np.array([m.yr(p[9:])-m.yr(p[:8]) for p in ps],'f4')]); del c2
        sr=O['srch'][L]; tow=R.sens>0; ab=abs(R.sens); kind={'T':sr&tow,'A':sr&~tow}; rng=np.random.default_rng(4100+ib*10+li); coh=R.coh; ice=np.r_[False,U.ice_free.values][g]
        cy=np.floor((F.N0-F.ST*(np.arange(y0,y1)+.5))/.1).astype(int); cx=np.floor((F.W0+F.ST*(np.arange(x0,x1)+.5))/.1).astype(int); cell=cx[None]*1000+cy[:,None]
        out=dict(block=bn,L=L,frame=f,pairs=pairs,quiet=[],clusters=[],plants=[],px=[])
        fl={s:np.any([O['flag']['all',s,L][me] for me in ('S1','S2')],0) for s in ('down','up')}
        def info(M): return dict(n=int(M.sum()),sens=float(ab[M].mean()),coh=float(coh[M].mean()),h=float(R.h[M].mean()),slope=float(R.slope[M].mean()),hp=float(R.hp[M].mean()*1000),cell=int(pd.Series(cell[M]).mode()[0]))
        # searched ground and flagged pixels, per kind, cell, slope and height class
        yy,xx=np.nonzero(sr); d=pd.DataFrame(dict(T=tow[yy,xx],cell=cell[yy,xx],sl=(R.slope[yy,xx]//5).astype(int),he=(R.h[yy,xx]//500).astype(int),ice_free=ice[yy,xx],down=fl['down'][yy,xx],up=fl['up'][yy,xx])); out['px']=d.groupby(['T','cell','sl','he','ice_free']).agg(n=('down','size'),down=('down','sum'),up=('up','sum')).reset_index().assign(block=bn,L=L)
        # clusters
        for s in ('down','up'):
            l,n=m.clusters(fl[s]&sr)
            for i in range(1,n+1):
                M=l==i; kd='T' if (M&tow).sum()*2>M.sum() else 'A'; q=M&(tow if kd=='T' else ~tow); z=(None,None)
                if q.sum()>=4: z=T.phasor(fa if s=='down' else -fa,wt,q)
                out['clusters'].append(dict(way=s,kind=kd,total=int(M.sum()),ice_free=bool(ice[M].mean()>=.5),mainunit=int(pd.Series(g[M]).mode()[0])-1,Z=z[0],W=z[1],**(info(q) if q.sum()>=4 else dict(n=int(q.sum()))),area=float(M.sum()*R.px*.001*R.py*.001) if R.px>1 else float(M.sum()*R.px*R.py)))
        # quiet patches
        el={k:v&~near&okU[g] for k,v in kind.items()}
        def patch(E,i,n,YX):
            Y,Xx=YX; d2=(Y-Y[i])**2+(Xx-Xx[i])**2; 
            while n>=4:
                k=np.argpartition(d2,n-1)[:n] if len(d2)>n else np.arange(len(d2))
                if len(k)==n and np.sqrt(d2[k].max())<=1.6*np.sqrt(n/np.pi)+1: return Y[k],Xx[k]
                n//=2
            return None
        used={k:np.zeros(g.shape,bool) for k in 'TA'}; tp=[]; Yt=np.nonzero(el['T']); Ya=np.nonzero(el['A'])
        if len(Yt[0])>=4 and len(Ya[0])>=200:
            for i in rng.permutation(len(Yt[0])):
                if used['T'][Yt[0][i],Yt[1][i]]: continue
                p=patch(None,i,int(rng.choice(sizes)),Yt)
                if p is None or used['T'][p].any(): continue
                used['T'][p]=True; tp.append(p)
            J=rng.integers(len(Ya[0]),size=3000); fe=lambda p:np.array([R.h[p].mean()/300,R.slope[p].mean()/5,coh[p].mean()/.08,ab[p].mean()/.1]); cache={}
            for p in tp:
                n=len(p[0]); 
                if n not in cache:
                    z=[patch(None,j,n,Ya) for j in J]; z=[a for a in z if a is not None and len(a[0])==n]; cache[n]=(z,np.array([fe(a) for a in z]).reshape(-1,4))
                z,Fz=cache[n]
                if not z: continue
                f0=fe(p); o=np.argsort(((Fz-f0)**2).sum(1)); a=next((z[j] for j in o[:400] if not used['A'][z[j]].any()),None)
                if a is None: continue
                used['A'][a]=True; r={}
                for k,q in (('T',p),('A',a)): M=np.zeros(g.shape,bool); M[q]=True; z_=T.phasor(fa,wt,M); r[k]=dict(Z=z_[0],W=z_[1],yx=(int(q[0].mean())+y0,int(q[1].mean())+x0),**info(M))
                r['diff']=abs(fe(a)-f0); out['quiet'].append(r)
        # plants
        thr={me:O['TH']['all'][0][L,me] for me in ('S1','S2')}; o=F.sums(fa[:K],wt[:K],R.dt,R.sh,R.per); rv=F.scoremaps(R,o,'all',R.sens)[1]
        for k in 'TA':
            cand=np.argwhere(kind[k]); cand=cand[(cand[:,0]>=12)&(cand[:,1]>=12)&(cand[:,0]<g.shape[0]-12)&(cand[:,1]<g.shape[1]-12)]
            if len(cand)<50: continue
            sg=tow if k=='T' else ~tow; ns=0
            for tr in range(4000):
                if ns>=40: break
                y,x=cand[rng.integers(len(cand))]; fps=[]
                for Ar in T.AR:
                    fp=X.footprint(R,y,x,Ar,rng)
                    if fp is None or min(fp[2].shape)<2 or (fp[2]>.5).sum()<3: continue
                    big=fp[2]>.5
                    if sg[fp[0],fp[1]][big].mean()<.8: continue
                    fps.append((Ar,fp,float(ab[fp[0],fp[1]][big].mean())))
                if not fps: continue
                ns+=1
                for Ar,fp,s_ in fps:
                    for v in rng.choice(T.RT,4,replace=False): r=T.plant(R,K,dt,-np.ones(len(pairs),'f4'),rv,wt,w1,Sn,C,c,sr,thr,fp,float(v),rng); out['plants'].append(dict(kind=k,site=f'{L}{bn}{k}{ns}',area=Ar,v=float(v),los=float(v)*s_,found=r is not None,ph=r))
        res.append(out); P_=pd.DataFrame(out['plants']); print(bn,L,'quiet pairs',len(out['quiet']),'clusters',len(out['clusters']),'plants',P_.groupby('kind').size().to_dict() if len(P_) else {},round(time.time()-t0),'s',flush=True); del fa,wt,w1,Sn,C,c,R
    pickle.dump(res,open(f'{F.P}sg/{bn}.pkl','wb')); print(bn,'DONE',flush=True)
if __name__=='__main__': main(sys.argv[1])
