"""signtest, added later (corrected): how fast a mirror image of nearby AWAY finds could be at each passing TOWARDS find, and how steep the searched TOWARDS ground is."""
import sys,json,pickle; sys.path.insert(0,'./work/fc/code'); import numpy as np,pandas as pd; from scipy import ndimage as ndi; import fc_core as F; from fc_core import m
P=F.P; cl=pd.read_pickle(P+'sg/clusters.pkl'); T=cl[(cl.way=='down')&(cl.kind=='T')]; A=cl[(cl.way=='down')&(cl.kind=='A')]; rows=[];sl=[]
for b in 'B00 B01 B02 B10 B11 B12 B13 B14'.split():
    R=pickle.load(open(f'{P}out/{b}.pkl','rb'))
    for L in R['info']:
        e=R['geo'][L]; tow=e['sens']>0; sl.append(e['slope'][R['srch'][L]&tow]); al=cl[(cl.way=='down')&(cl.block==b)&(cl.L==L)]
        if not (al.kind=='T').any(): continue
        l,n=m.clusters(np.any([R['flag']['all','down',L][x] for x in('S1','S2')],0)&R['srch'][L]); assert n==len(al); S=np.zeros(l.shape); W=np.zeros(l.shape); fast=A[(A.block==b)&(A.L==L)].los.max()
        for i,c in enumerate(al.itertuples(),1):
            M=(l==i)&~tow
            if M.any(): S[M]=c.los if c.kind=='A' and np.isfinite(c.los) else 0; W[M]=1
        mi,w=(ndi.gaussian_filter(x,15,mode='constant') for x in (S,W))
        for i,c in enumerate(al.itertuples(),1):
            if c.kind=='T' and c.pL: M=(l==i)&tow; rows.append((c.los,c.vL*max(c.sens,.3),mi[M].mean(),w[M].mean()*fast))
short,long_,mir,bound=np.array(rows).T; s=np.concatenate(sl); O=json.load(open(P+'sg/signtest_result.json')); X=O['added_later']['mirror_check']; [X.pop(k,None) for k in ('largest_mirror_speed_for_passing','needed')]
X['mirror_speed_line_of_sight']=dict(what='sum over the AWAY finds of the look of (weight in the local reference) x (own short-pair line-of-sight speed), at the 21 passing TOWARDS finds',largest=round(mir.max(),2),largest_share_of_own_long_speed=round((mir/long_).max(),2),largest_share_of_own_short_speed=round((mir/short).max(),2),if_all_AWAY_finds_moved_as_fast_as_the_fastest_in_the_look=dict(largest=round(bound.max(),2),finds_where_it_reaches_own_long_speed=int((bound>=long_).sum())))
O['added_later']['TOWARDS_steepness_deg']=dict(median=round(float(np.median(s)),1),share_below_21=round(float((s<21).mean()),2),max=round(float(s.max()),1)); json.dump(O,open(P+'sg/signtest_result.json','w'),indent=1,default=float); print(json.dumps([X,O['added_later']['TOWARDS_steepness_deg']]))
