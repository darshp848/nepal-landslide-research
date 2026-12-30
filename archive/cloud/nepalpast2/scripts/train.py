"""Small object model trained on Glacier Bay only, judged by leaving whole years out. usage: train.py GLBA_DIR OUT.joblib"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import match,pandas as pd,numpy as np,joblib,json
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
FA=['px','s_mean','s_p25','pre','post','dnir','dnir_sd','edge','ringhi','ringold','oldin','comp','solid','elong','lenm','slope','flat','st35','drop','dstm','icefr','act','datesd','gap','nobs','Pmx','Nx','nds','ngr','brt','up','rise']
def prep(R):
    X=R[FA].copy(); X['px']=np.log(X.px); X['lenm']=np.log(X.lenm+1); X['dstm']=np.log(X.dstm+30); X['act']=np.log(X.act+1e-3); X['gap']=np.log(X.gap.clip(1)); X['nobs']=np.minimum(X.nobs,8); return X.astype(np.float32)
def model(): return RandomForestClassifier(600,min_samples_leaf=3,max_features=6,class_weight='balanced_subsample',n_jobs=2,random_state=20261224)
def nms(R,d):
    drop=set()
    for y,s in R.groupby('y'):
        L=dict(np.load(f'{d}/labels/{y}.npz')); a=s[s.ch=='A'].set_index('lab'); h=s[s.ch=='H']
        if 'pi' not in s: s=s.assign(pi=s.index)
        ai=dict(zip(s[s.ch=='A'].lab,s[s.ch=='A'].index)); best={}
        for i,o in h.iterrows():
            q=L['A'][o.yy:o.yy+o.hh,o.x:o.x+o.ww][L['H'][o.yy:o.yy+o.hh,o.x:o.x+o.ww]==o.lab]; q=q[q>0]
            if len(q)==0: continue
            best.setdefault(np.bincount(q).argmax(),[]).append((o.p,i))
        for l,c in best.items():
            if l not in ai: continue
            if R.p[ai[l]]>=max(c)[0]: drop|={i for _,i in c}
            else: drop.add(ai[l])
    return R[~R.index.isin(drop)]
if __name__=='__main__':
    d,out=sys.argv[1:3]; C=os.path.dirname(os.path.abspath(d)); R=pd.read_pickle(d+'/objects.pkl'); R=R[(R.ch!='B')]
    g=match.glba(C); g=g[g.t1>='1986-06-01'].reset_index(drop=True); km=g['area'].values.copy(); G,M=match.match(g,R,d)
    pos=set(M[(M.fo>=.3)|(M.fe>=.4)].obj); R=R[(R.y<=2020)|R.index.isin(pos)]
    y=R.index.isin(pos).astype(int); X=prep(R); wt=np.where(y==1,1.0,1.0); p=np.zeros(len(R))
    for tr,te in GroupKFold(10).split(X,y,R.y): p[te]=model().fit(X.iloc[tr],y[tr]).predict_proba(X.iloc[te])[:,1]
    R=R.assign(p=p,pos=y); M=M.merge(R[['p']],left_on='obj',right_index=True)
    # keep one object where the two score levels overlap: the higher model score wins
    R=nms(R,d); M=M[M.obj.isin(R.index)]
    print('objects',len(R),'positive',y.sum(),'events',len(g))
    for c in (.1,.15,.2,.25,.3,.35,.4,.5,.6):
        s=R[R.p>=c]; f=np.isin(np.arange(len(g)),M[M.p>=c].k); print(f'cut {c}: kept {len(s)} (>=0.1km2 {(s.px>=111).sum()}) true {s.pos.sum()} events {f.sum()}/{len(g)}  >=0.5: {(f&(km>=.5)).sum()}/{(km>=.5).sum()}')
    m=model().fit(X,y); joblib.dump(dict(model=m,features=FA),out); R.to_pickle(d+'/cv.pkl')
    print(pd.Series(m.feature_importances_,FA).sort_values(ascending=False).round(3).head(12).to_dict())
