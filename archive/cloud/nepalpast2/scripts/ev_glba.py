import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); W=sys.argv[1]
import match,pandas as pd,numpy as np
R=pd.read_pickle(W+'/glba2/objects.pkl'); g=match.glba(W); g=g[(g.t1>='1986-06-01')].reset_index(drop=True); km=g['area'].copy()
G,M=match.match(g,R,W+'/glba2'); f=g.index.isin(M.k); big=(km>=.5).values
print('objects',R.groupby('ch').size().to_dict(),'events',len(g),'hit',f.sum(),'| >=0.5:',big.sum(),(f&big).sum())
for e,s in M.groupby('id'):
    o=R.loc[s.obj]; print(e,round(s['area'].iloc[0],2),[(r.ch,r.y,round(r.fe,2),round(r.fo,2),R.px[r.obj],int(R.s_mean[r.obj])) for r in s.itertuples()][:4])
print('missed',[(i,round(a,2),str(t)[:10]) for i,a,t in zip(g.id[~f],km[~f],g.t1[~f])])
