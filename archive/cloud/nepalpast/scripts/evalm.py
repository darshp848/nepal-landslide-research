
"""evalm: matching candidates to survey polygons, joining the two looks of one year, ranking."""
import numpy as np,pandas as pd,detect,cv2
from rasterio.features import rasterize
FE=['area','comp','solid','elong','inr','sl','flat','erange','elevr','dsteep','drop','ice','dnd','ndp','nd','z','nv','lb','col','sw','ringice','ringnew','widebare','anom','looks','nval','lbsd','edgebare','next','tanl','topbare','topsl','con','dlb','dring','frb','ng','dkwide','pwb','rec1','rec2','recring']
def run(d,years,wins=('a','b')):
    D=[];L={}
    for w in wins:
        df,lb=detect.detect(d,years,w)
        if len(df)==0: continue
        df['cid0']=df.cid;df['cid']=[w+str(c) for c in df.cid];L.update({w+str(c):l for c,l in lb.items()});D.append(df)
    df=pd.concat(D,ignore_index=True) if D else pd.DataFrame();
    return df,L
def match(df,lb,ev,b,buf=30,minov=.3,late=1):
    """a candidate matches an event when it overlaps the mapped outline by 30 % of the smaller of the two and its year is the event's first-seen year or the next"""
    out=np.full(len(df),-1);ov=np.zeros(len(df))
    M={e.eid:rasterize([(e.geometry.buffer(buf),1)],(b.h,b.w),transform=b.tr,dtype='uint8') for e in ev.itertuples()}
    P={e.eid:max(1,int(M[e.eid].sum())) for e in ev.itertuples()}
    for k,(yr,cid) in enumerate(zip(df.year.values,df.cid.values)):
        E=[e for e in ev.itertuples() if e.yr<=yr<=e.yr+late]
        if not E: continue
        Y0,X0,_,sh=lb[cid];m=None
        for e in E:
            c=M[e.eid][Y0:Y0+sh[0],X0:X0+sh[1]]
            if not c.any(): continue
            if m is None: m=detect.unpack(lb[cid])
            i=(c&m).sum();f=i/min(m.sum(),P[e.eid])
            if f>minov and f>ov[k]: out[k]=e.eid;ov[k]=f
    return out,ov
def merge(df,lb):
    """same ground flagged in both looks of a year, or again the next year: keep the best-ranked one. needs column p"""
    df=df.sort_values('p',ascending=False).reset_index(drop=True);keep=[];kept={}
    for r in df.itertuples():
        Y0,X0,_,sh=lb[r.cid];m=detect.unpack(lb[r.cid]);dup=False
        for (yr,A0,B0,am) in kept.get(int(r.cy)//200*1000+int(r.cx)//200,[]):
            if abs(yr-r.year)>1: continue
            y0,y1=max(Y0,A0),min(Y0+sh[0],A0+am.shape[0]);x0,x1=max(X0,B0),min(X0+sh[1],B0+am.shape[1])
            if y1>y0 and x1>x0 and (m[y0-Y0:y1-Y0,x0-X0:x1-X0]&am[y0-A0:y1-A0,x0-B0:x1-B0]).sum()>.3*min(m.sum(),am.sum()): dup=True;break
        keep.append(not dup)
        if not dup:
            a,b=int(r.cy)//200,int(r.cx)//200
            for i in (-1,0,1):
                for j in (-1,0,1): kept.setdefault((a+i)*1000+b+j,[]).append((r.year,Y0,X0,m))
    return df[np.array(keep)].reset_index(drop=True)
def score(df,E):
    hit=set(df.eid)-{-1};b=E.area_ev>=.5
    return 'events %d hit %d; big %d hit %d; cand %d matched %d'%(len(E),E.eid.isin(hit).sum(),b.sum(),E[b].eid.isin(hit).sum(),len(df),(df.eid>=0).sum())
