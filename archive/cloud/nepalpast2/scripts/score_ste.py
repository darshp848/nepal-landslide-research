"""One-time score on Saint Elias. usage: score_ste.py CACHE OUT read1.json read2.json"""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import match,numpy as np,pandas as pd
W,out,f1,f2=sys.argv[1:5]; d=W+'/ste'; K=pd.read_pickle(out+'_key.pkl'); S=pd.read_pickle(out+'_patches.pkl'); a,b=[{int(k):v for k,v in json.load(open(f)).items()} for f in (f1,f2)]
K['r1']=K.n.map(a); K['r2']=K.n.map(b); K['s']=K.r1+K.r2; assert K.s.notna().all(); K['kept']=K.s>=2
g=match.ste(W); g['ss']=[match.season(t) if pd.notna(t) else i for t,i in zip(g.t1,g.iy)]; print('survey',len(g),'no date',g.t1.isna().sum()+g.t0.isna().sum()); g=g[g.t0.notna()&g.t1.notna()].reset_index(drop=True); km=g['area'].values.copy(); ss=g.ss.values
R=pd.read_pickle(d+'/objects.pkl'); G,Mall=match.match(g,R,d); M=Mall[Mall.obj.isin(S.index)].copy(); M['grp']=S.grp.reindex(M.obj).values
C=K[K.kind=='cand'].copy(); kept=set(C[C.kept].obj); C['true']=C.obj.isin(M.grp); C.to_pickle(out+'_scored.pkl')
E=g.drop(columns='geometry').assign(km2=km,raw_hit=[k in set(Mall.k) for k in range(len(g))],cand=[k in set(M.k) for k in range(len(g))],found=[k in set(M[M.grp.isin(kept)].k) for k in range(len(g))])
E=E[(E.ss>=1999)&(E.ss<=2019)]; E.to_csv(out+'_events.csv',index=False)
for n,q in (('>=0.5',E.km2>=.5),('0.1-0.5',E.km2<.5),('>=1.0',E.km2>=1)): print(n,'events',q.sum(),'any patch',(E.raw_hit&q).sum(),'candidate',(E.cand&q).sum(),'FOUND',(E.found&q).sum(),round((E.found&q).sum()/max(1,q.sum()),3))
print('kept candidates',len(kept),'in survey',C[C.kept].true.sum(),'precision',round(C[C.kept].true.mean(),3)); s=C[C.s>=3]; print('  sure',len(s),s.true.sum(),' unsure',(C.s==2).sum(),C[C.s==2].true.sum())
print('dropped but in survey',int(C[~C.kept].true.sum()),'of',int((~C.kept).sum())); print('agreement 0/1/2',round((K.r1==K.r2).mean(),3),'keep-level',round(((K.r1>0)==(K.r2>0)).mean(),3))
for k in ('blank','known'): q=K[K.kind==k]; print(k,len(q),'kept',int(q.kept.sum()),'r1>0',int((q.r1>0).sum()),'r2>0',int((q.r2>0).sum()))
