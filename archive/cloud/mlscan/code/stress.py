"""Season and height-delay stress tests on development regions, leave-one-region-out models. usage: stress.py WORK"""
import os,sys,pickle,copy; W=sys.argv[1]; os.environ['FEAT']=W+'/feat'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import evalu as ev,mlcore as m,pandas as pd,numpy as np,lightgbm as lgb
DEV=['PAMR','TIBE','HENG','TIEN','NEPA','KUNL','NZSA','CAUC']; _,_,TH=pickle.load(open(W+'/loro/l50.pkl','rb')); o=[]
def names(F): k=sorted(F); return np.stack([F[a] for a in k]),k
for n in DEV:
    R=m.Region(f'{W}/lic/{n}',want_u=False); g=ev.geo(n); B=lgb.Booster(model_file=f'{W}/loro/l50_{n}.txt'); mo=R.month(); warm=np.isin(mo,[11,12,1,2,3,4] if R.lat<0 else [5,6,7,8,9,10]); rng=np.random.default_rng(5)
    k=min(warm.sum(),(~warm).sum()); pick=lambda q:np.isin(np.arange(len(q)),rng.choice(np.flatnonzero(q),k,False))
    RR={'all':R,'warm half-year':R.subset(pick(warm)),'cold half-year':R.subset(pick(~warm))}; D=copy.copy(R); H=(R.h-np.median(R.h))/1000; X=m.G(rng.normal(size=(400,400)),50); X=X/X.std()
    D.w=np.angle(np.exp(1j*(R.w+np.stack([b*H*(1+.4*X)*(1 if s else 1) for b,s in zip(rng.normal(0,3,len(R.pairs)),R.valid.any((1,2)))])))).astype('f4'); D.w[~R.valid]=0; RR['height delay added']=D
    for v,Q in RR.items():
        F=m.features(Q,-Q.w,Q.c); S=m.simple(Q,F); A,nm=names(F); sc={'trees':ev.pmap(B,A,nm,g['ok']),'S2':S['S2'],'S1z':m.smooth_score(S['S1z'],1)}; th={a:m.thr_for(b,g['ok'],g['km2'],1.) for a,b in sc.items()}; fixed=m.clusters(g['ok']&(sc['trees']>=TH[n][1.]))[1]/g['km2']*100
        r={a:[] for a in sc}
        for s in (100,101):
            P=m.plants(R,s,n=40); w,c,_=m.add(Q,-Q.w,Q.c,None,P,s); F=m.features(Q,w,c); S=m.simple(Q,F); A,nm=names(F); q={'trees':ev.pmap(B,A,nm,g['ok']),'S2':S['S2'],'S1z':m.smooth_score(S['S1z'],1)}
            for a in q: r[a]+=list(m.hits(q[a],g['ok'],th[a],ev.feet(P))[0])
        for a in r: o.append(dict(region=n,variant=v,method=a,recall=np.mean(r[a]),pairs=len(Q.pairs),coh=float(Q.c[:,g['ok']].mean()),false_at_old_threshold=fixed if a=='trees' else np.nan))
    print(n,'done',flush=True); pd.DataFrame(o).to_csv(W+'/stress.csv',index=False)
