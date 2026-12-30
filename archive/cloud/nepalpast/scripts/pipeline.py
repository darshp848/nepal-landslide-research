
"""pipeline.py: train the ranker on Glacier Bay, list candidates elsewhere, source points, eye-check decoys."""
import sys,os,json,pickle,numpy as np,pandas as pd,cv2,warnings
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));warnings.filterwarnings('ignore')
import detect,evalm
from sklearn.ensemble import ExtraTreesClassifier
SEED=20261224;ST='./work/data/stacks/'
def train(df):
    """df: Glacier Bay candidates with column eid (>=0 when matched to the published list)"""
    A=df[df.typ=='A'];return ExtraTreesClassifier(800,min_samples_leaf=3,class_weight='balanced',n_jobs=2,random_state=0).fit(A[evalm.FE].fillna(-1),(A.eid>=0).values)
def scoreB(d):
    """off-ice change has no Glacier Bay examples, so it gets a fixed formula: strength of change times size, on ground shaped like a deposit"""
    ok=(d['drop']>=300)&(d.inr>=100)&(d.solid>=.5)&(d.flat>=.4);return np.where(ok,d.z*np.sqrt(d.area),0)
def candidates(block,years,model):
    f='./work/data/cand_%s.pkl'%block
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    df,lb=evalm.run(ST+block,years)
    if len(df):
        df['p']=0.;a=df.typ=='A'
        if a.any(): df.loc[a,'p']=model.predict_proba(df.loc[a,evalm.FE].fillna(-1))[:,1]
        df.loc[~a,'p']=scoreB(df[~a])/1e3
        df=pd.concat([evalm.merge(df[a],lb) if a.any() else df[a],evalm.merge(df[~a&(df.p>0)],lb) if (~a&(df.p>0)).any() else df[a][:0]],ignore_index=True)
        df['block']=block;k=set(df.cid);lb={c:l for c,l in lb.items() if c in k}
    pickle.dump((df,lb),open(f+'.tmp','wb'));os.replace(f+'.tmp',f);return df,lb
def shortlist(C,nbig,nsmall,nB):
    """C: pooled candidates. best-ranked nbig of 0.4 km2 or more, nsmall smaller, nB off ice; 0.1 km2 floor with one-pixel-edge slack (0.07)"""
    A=C[C.typ=='A'].sort_values('p',ascending=False);B=C[C.typ=='B'].sort_values('p',ascending=False)
    return pd.concat([A[A.area>=.4].head(nbig),A[A.area<.4].head(nsmall),B.head(nB)],ignore_index=True)
def source_point(st,mask,Y0,X0):
    """climb the steepest way up from the top of the changed ground, at most 1.5 km; the source is the first place where the ground is 30 degrees or steeper and stays so for the next 150 m. otherwise the steepest cell within 500 m above the top; otherwise the top."""
    z=cv2.GaussianBlur(st['z'],(0,0),2);sl=st['sl'];H,W=z.shape;yy,xx=np.where(mask);yy=yy+Y0;xx=xx+X0;k=np.argmax(z[yy,xx]);y,x=int(yy[k]),int(xx[k]);top=(y,x);path=[(y,x)];dist=0
    while dist<1650:
        b=None
        for i in (-1,0,1):
            for j in (-1,0,1):
                if (i or j) and 0<=y+i<H and 0<=x+j<W:
                    g=(z[y+i,x+j]-z[y,x])/np.hypot(i,j)
                    if g>0 and (b is None or g>b[0]): b=(g,y+i,x+j)
        if b is None: break
        dist+=30*np.hypot(b[1]-y,b[2]-x);y,x=b[1],b[2];path.append((y,x))
    S=np.array([sl[p] for p in path])
    for i in range(len(path)):
        if S[i]>=30 and S[i:i+6].mean()>=30 and len(S[i:i+6])>=3: return path[i]
    y,x=top;s=(slice(max(0,y-17),y+18),slice(max(0,x-17),x+18));q=np.where(z[s]>z[y,x],sl[s],0)
    if q.max()>=30: i,j=np.unravel_index(np.argmax(q),q.shape);return s[0].start+i,s[1].start+j
    return top
def nochange(blocks,n,C,rng,maxd=1000,years=(1992,2024)):
    """decoys with nothing flagged: random spots on or beside ice, within 600 m of steep ground, random year, no candidate within 1 km and 2 years"""
    out=[]
    while len(out)<n:
        b=blocks[rng.integers(len(blocks))];st=np.load(ST+b+'/static.npz');sl=st['sl'];di=st['di'];H,W=sl.shape
        y,x=rng.integers(60,H-60),rng.integers(60,W-60)
        if di[y,x]>maxd or sl[y,x]>30 or (sl[max(0,y-20):y+21,max(0,x-20):x+21]>=30).mean()<.1: continue
        yr=int(rng.integers(*years));w='ab'[rng.integers(2)];c=C[(C.block==b)&(abs(C.year-yr)<=2)]
        if len(c) and np.hypot(c.cy-y,c.cx-x).min()<33: continue
        z=np.load(ST+'%s/%d%s.npz'%(b,yr,w))['cls'][y-20:y+21,x-20:x+21]
        if ((z==1)|(z==2)).mean()<.8: continue
        out.append(dict(block=b,cy=y,cx=x,year=yr,win=w,px=int(rng.choice([150,300,600,1200])),typ='none',cid='none'))
    return pd.DataFrame(out)
