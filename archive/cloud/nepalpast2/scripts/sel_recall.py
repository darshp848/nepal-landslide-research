import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import cands,match,pandas as pd,numpy as np
W=sys.argv[1]; d=W+'/glba2'; R=pd.read_pickle(d+'/cv.pkl'); g=match.glba(W); g=g[g.t1>='1986-06-01'].reset_index(drop=True); km=g['area'].values.copy(); G,M=match.match(g,R,d)
S=R[((R.px>=444)&(R.p>=float(sys.argv[2])))|((R.px>=111)&(R.px<444)&(R.p>=float(sys.argv[3])))]; f=np.isin(np.arange(len(g)),M[M.obj.isin(S.index)].k)
print(sys.argv[2:],'sel',len(S),'groups',cands.group(S).grp.nunique(),'events',f.sum(),len(g),'big',(f&(km>=.5)).sum(),(km>=.5).sum(),'missed big',[(i,round(k,1)) for i,k in zip(g.id[~f&(km>=.5)],km[~f&(km>=.5)])])
