"""Candidate list from scored objects + blind sheets. Functions used by the test and the search."""
import sys,os,numpy as np,pandas as pd,cv2,joblib,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import sheets,train
def select(R): return R[((R.px>=444)&(R.p>=.02))|((R.px>=111)&(R.px<444)&(R.p>=.05))]          # cuts set on Glacier Bay
def selectB(R):
    """bare-ground channel: fixed plain rule (Glacier Bay has no event of this kind to train on)"""
    return R[(R.ch=='B')&(R.px>=222)&(R.s_mean>=125)&(R.edge>=80)&(R.rise>=300)&(R['drop']>=100)&(R.up>=.05)]
def score(d,model):
    R=pd.read_pickle(d+'/objects.pkl'); R=R[R.ch!='B'].copy(); m=joblib.load(model); R['p']=m['model'].predict_proba(train.prep(R))[:,1]; return train.nms(R,d)
def group(S,gap=15):
    """fragments of one break: same year, boxes within 15 px (450 m) -> one candidate"""
    S=S.sort_values('p',ascending=False); idx=list(S.index); par={i:i for i in idx}
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    for y,s in S.groupby('y'):
        v=s[['x','yy','ww','hh']].to_numpy(); ii=list(s.index)
        for a in range(len(ii)):
            for b in range(a+1,len(ii)):
                if v[a][0]-gap<v[b][0]+v[b][2] and v[b][0]-gap<v[a][0]+v[a][2] and v[a][1]-gap<v[b][1]+v[b][3] and v[b][1]-gap<v[a][1]+v[a][3]:
                    ra,rb=f(ii[a]),f(ii[b]); 
                    if ra!=rb: par[rb]=ra
    S=S.assign(grp=[f(i) for i in S.index]); return S
def outline(reg,d,o,cx,cy,half,px):
    L=np.load(f'{d}/labels/{o.y}.npz')[o.ch]; h,w=L.shape; n=int(2*half); r0,c0=int(cy-half),int(cx-half); q=np.zeros((n,n),np.uint8)
    a0,a1,b0,b1=max(0,r0),min(h,r0+n),max(0,c0),min(w,c0+n); q[a0-r0:a1-r0,b0-c0:b1-c0]=(L[a0:a1,b0:b1]==o.lab); q=cv2.resize(q,(px,px),interpolation=cv2.INTER_NEAREST)
    return cv2.findContours(q,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
def item(reg,d,o,label,px=128,dates=False):
    cx,cy=o.x+o.ww/2,o.yy+o.hh/2; half=max(45,.85*max(o.ww,o.hh)); (lab,ims,cap),K=sheets.row(reg,label,cx,cy,half,o['last'].toordinal(),o['first'].toordinal(),px,dates)
    k=K[2]; im=reg.crop(k,cx,cy,half,px)[0].copy() if k is not None else np.zeros((px,px,3),np.uint8)
    cv2.drawContours(im,outline(reg,d,o,cx,cy,half,px),-1,(255,255,0),1); ims=[None if i is None else reg.crop(kk,cx,cy,half,px)[0] for i,kk in zip(ims,K)]
    return (label,ims+[im],[c if dates else '' for c in cap]+['%.1fkm'%(2*half*.03)]),K
def sheets_for(items,path,px=128,rows=10,cols=2):
    out=[]
    for k in range(0,len(items),rows*cols): p=f'{path}{k//(rows*cols)+1:02d}.jpg'; sheets.sheet(items[k:k+rows*cols],p,px,cols); out.append(p)
    return out
