"""Glacier Bay practice set for the readers (cross-checked scores), truth kept apart. usage: practice.py CACHE"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import cands,sheets,pandas as pd,numpy as np
W=sys.argv[1]; d=W+'/glba2'; R=pd.read_pickle(d+'/cv.pkl'); S=cands.group(cands.select(R)); print(len(S),'groups',S.grp.nunique(),'pos groups',S.groupby('grp').pos.max().sum())
T=S.loc[S.grp.unique()]; T['truth']=S.groupby('grp').pos.max(); pos=T[T.truth==1]; neg=T[T.truth==0].sample(120-len(pos),random_state=5)
T=pd.concat([pos,neg]).sample(frac=1,random_state=7); reg=sheets.Region(d); it=[cands.item(reg,d,o,'%d'%(n+1))[0] for n,(i,o) in enumerate(T.iterrows())]
print(len(pos),cands.sheets_for(it,W+'/prac')); T.to_pickle(W+'/prac.pkl'); print('B rule in GLBA',len(cands.selectB(pd.read_pickle(d+'/objects.pkl'))))
