"""Freeze the scanner: trees on all 8 development regions, 'cannot see' model, object-confidence calibration. usage: final_model.py WORK OUTDIR"""
import os,sys,pickle,json; W,O=sys.argv[1:3]; os.environ['FEAT']=W+'/feat'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import evalu as ev,mlcore as m,pandas as pd,numpy as np,lightgbm as lgb
from sklearn.linear_model import LogisticRegression
DEV=['PAMR','TIBE','HENG','TIEN','NEPA','KUNL','NZSA','CAUC']; CA={n:ev.rows(n) for n in DEV}; cols=CA['PAMR'][3]; os.makedirs(O,exist_ok=True)
B=ev.fit(DEV,cols,CA,50.); B.save_model(O+'/mlscan_trees.txt'); a,b,th=pickle.load(open(W+'/loro/l50.pkl','rb'))
d=a[a.ff==1.]; X=lambda d:np.column_stack([np.minimum(abs(d.sens),1),d.coh,np.log(d.area),np.log(np.abs(d.rate)),abs(d.sens)*np.log(np.abs(d.rate))])
mu,sd=X(d).mean(0),X(d).std(0); c=LogisticRegression(C=1.).fit((X(d)-mu)/sd,d.hit); thr=float(np.median([t[1.] for t in th.values()])); lo=float(np.median([t[2.] for t in th.values()]))
# object confidence: clusters at the 2-per-100-km2 threshold on held-out development regions; true if it matches a planted mover
def objects(n,score_fn,thr2,seeds):
    g=ev.geo(n); o=[]
    for s in seeds:
        A,nm,S,P=ev.ld(f'{n}_te{s}'); q=score_fn(A,nm,g); l,k=m.clusters(g['ok']&(q>=thr2)); T=np.zeros((400,400),bool)
        for p in P: T[p['Y'],p['X']]|=p['p']>.5
        T=m.ndi.binary_dilation(T,m.S8,2)
        for i,sl in enumerate(m.ndi.find_objects(l),1): z=l[sl]==i; v=q[sl][z]; o.append((n,float(v.max()),float(np.log(z.sum())),float(T[sl][z].mean()>=.2)))
    return o
if __name__=='__main__':
    O2=[]
    for n in DEV: bn=lgb.Booster(model_file=f'{W}/loro/l50_{n}.txt'); O2+=objects(n,lambda A,nm,g:ev.pmap(bn,A,nm,g['ok']),th[n][2.],range(100,104))
    O2=pd.DataFrame(O2,columns=['region','pmax','lpx','true']); lg=lambda p:np.log(np.clip(p,1e-4,1-1e-4)/(1-np.clip(p,1e-4,1-1e-4))); Z=np.column_stack([lg(O2.pmax),O2.lpx]); k=LogisticRegression(C=100).fit(Z,O2.true)
    json.dump(dict(features=cols,threshold_1per100=thr,threshold_2per100=lo,see=dict(mu=mu.tolist(),sd=sd.tolist(),coef=c.coef_[0].tolist(),b=float(c.intercept_[0]),inputs=['abs_sens','coherence','log_area_km2','log_rate','abs_sens*log_rate'],ref_rate=10,ref_area=.5,cut=.25),conf=dict(coef=k.coef_[0].tolist(),b=float(k.intercept_[0]),inputs=['logit_pmax','log_pixels'])),open(O+'/mlscan_config.json','w'),indent=1)
    print('threshold',thr,lo,'per region',{n:round(t[1.],3) for n,t in th.items()}); print('see coef',c.coef_,c.intercept_); print('objects',len(O2),'true share',O2.true.mean(),k.coef_,k.intercept_)
    print(pd.Series(B.feature_importance('gain'),cols).sort_values(ascending=False).head(15).round(0).to_dict())
