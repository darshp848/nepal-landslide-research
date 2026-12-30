
"""history.py: does the list of earlier collapses hold more later ones than steepness and height on the same area? Rules of whichslope_frozen_rule.md."""
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
SEED=20261224
def dedupe(ev,r=500):
    ev=ev.sort_values(['year','x']).reset_index(drop=True);keep=[]
    for i in range(len(ev)):
        if all(np.hypot(ev.x[i]-ev.x[j],ev.y[i]-ev.y[j])>r for j in keep): keep.append(i)
    return ev.loc[keep].reset_index(drop=True)
def test(cells,ev,split,radius,nboot=2000):
    """cells: x,y (one metric grid), slope, elev, km2: searched steep cells. ev: x,y,year,slope,elev. list = year<=split, scored = later ones, once per 500 m"""
    L=ev[ev.year<=split];T=dedupe(ev[ev.year>split]);tot=cells.km2.sum()
    if len(L)<2 or len(T)==0: return dict(n_list=len(L),n_later=len(T))
    d,_=cKDTree(L[['x','y']].values).query(cells[['x','y']].values);inH=d<=radius;aH=cells.km2[inH].sum()
    mu,sd=cells.elev.mean(),cells.elev.std();rng=np.random.default_rng(SEED);bg=cells.iloc[rng.choice(len(cells),min(5000,len(cells)),replace=False)]
    F=lambda q:np.c_[q.slope.values,(q.elev.values-mu)/sd]
    X=np.r_[F(L),F(bg)];y=np.r_[np.ones(len(L)),np.zeros(len(bg))]
    m=make_pipeline(StandardScaler(),LogisticRegression(C=1,class_weight='balanced')).fit(X,y)
    p=m.predict_proba(F(cells))[:,1];o=np.argsort(-p);cut=p[o][min(len(o)-1,np.searchsorted(cells.km2.values[o].cumsum(),aH))]
    dom=T.slope.values>=30   # an event whose own cell is under 30 degrees is missed by every list
    dT,_=cKDTree(L[['x','y']].values).query(T[['x','y']].values)
    h=(dT<=radius)&dom;b=(m.predict_proba(F(T))[:,1]>=cut)&dom;far=dT>500
    blk=(T.x//10000).astype(int).astype(str)+'_'+(T.y//10000).astype(int).astype(str);u=blk.unique();ix=[np.where(blk==k)[0] for k in u]
    rs=np.random.default_rng(SEED);D=[];HH=[];BB=[]
    for _ in range(nboot):
        i=np.concatenate([ix[k] for k in rs.integers(0,len(u),len(u))]);HH.append(h[i].mean());BB.append(b[i].mean());D.append(h[i].mean()-b[i].mean())
    q=lambda v:[float(a) for a in np.percentile(v,[2.5,97.5])]
    return dict(n_list=len(L),n_later=len(T),ground_km2=float(tot),watched_km2=float(aH),watched_share=float(aH/tot),share_history=float(h.mean()),share_history_ci=q(HH),
        share_simple=float(b.mean()),share_simple_ci=q(BB),diff=float(h.mean()-b.mean()),diff_ci=q(D),in_domain=int(dom.sum()),share_history_not_same_scar=float(h[far].mean()) if far.any() else np.nan,n_not_same_scar=int(far.sum()))
