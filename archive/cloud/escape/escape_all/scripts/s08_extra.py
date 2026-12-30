"""Checks added AFTER the marks were scored; none changes a mark.
X1: the ground really covered on 26 August (Copernicus EMSR927 outline) used as the flood instead of 10-30 m above the river.
X2: people keep to mapped paths (at most 20 m off them): how many quickest ways out cross a river, and what is left if crossings go."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
from s03_model import pick
from s05_score import avail
import s06_check2026 as k6
def one(i,E,A,g,xy,zone,sf,K=20,av=None,t38=None):
    s=C['settlements'][i]; T=window(s)[2]; z,sl,riv,net=g['z'],g['sl'],g['riv'],g['net']; c,r=(~T)*(xy[:,0],xy[:,1]); cell=r.astype(int)*NX+c.astype(int); inz=zone.ravel()[cell]
    zc=zone.ravel()[net['cell']]; fl=(net['cross']|(2*(zc[net['src']]|zc[net['adj']])).astype('u1')).astype('u1'); oka=(sl<=C['a_max_slope_deg'])&~riv; okb=(sl<C['offpath_max_slope_deg'])&~riv
    def go(ok,K,drop):
        Tc,X,B,Tn,XN,BN=solve(z,ok,sf,K,net,fl,drop); net['_X'],net['_B']=XN,BN; return pick(xy,T,z,Tc,X,B,Tn if K>=0 else None,net,ok)
    a=go(oka,-1,0)[0]; b,x,bk=go(okb,K,0); c3=go(okb,K,3)[0]; c1=go(okb,K,1)[0]; q=inz; n=int(q.sum())
    if not n: return dict(n=0)
    f=lambda t,m:(t[q]/60<=m) if m>0 else np.zeros(n,bool); md=lambda t: round(float(np.median(t[q]))/60,1) if np.isfinite(np.median(t[q])) else None
    W=np.isfinite(b)&((x>0)|(bk>=C['wrongway']['bank_m'])); o=dict(n=n,med_a=md(a),med_b=md(b),med_c=md(c3),p90_a=round(float(np.percentile(np.where(np.isfinite(a[q]),a[q],1e6),90))/60,1),
      a=round(float(f(a,av).mean()),3),b=round(float(f(b,av).mean()),3),c=round(float(f(c3,av).mean()),3),c1=round(float(f(c1,av).mean()),3),a_not_c=round(float((f(a,av)&~f(c3,av)).mean()),3),a_not_c1=round(float((f(a,av)&~f(c1,av)).mean()),3),a38=round(float(f(a,t38).mean()),3),c38=round(float(f(c3,t38).mean()),3),
      cross=round(float((np.isfinite(b)&(x>0))[q].mean()),3),wrong=round(float(W[q].mean()),3),nopath_b=round(float((~np.isfinite(b[q])).mean()),3),nopath_c=round(float((~np.isfinite(c3[q])).mean()),3))
    o['share_by_speed']={v:round(float((f(a/v,av)&~f(c3/v,av)).mean()),3) for v in C['speeds_mps']}; o['num_a_not_c']=int((f(a,av)&~f(c3,av)).sum()); return o
if __name__=='__main__':
    road,brd,ev,aoi=k6.emsr(); E=unary_union([q for k,q in ev]); A=unary_union([q for k,q in aoi]); M=pickle.load(open(R+'/data/model.pkl','rb')); out=dict(observed={},paths_only={})
    for i,s in enumerate(C['settlements']):
        n=s['name']; g=pickle.load(open(R+'/data/ground_%02d.pkl'%i,'rb')); T=window(s)[2]; xy=M[i]['xy']; v3,v38=avail(n,'alarm3'),avail(n,'alarm38')
        out['paths_only'][n]=one(i,E,A,g,xy,g['Z'][20][0],g['Z'][20][1],4,v3,v38)
        em=rasterize([(E,1)],(NY,NX),transform=T).astype(bool); ar=rasterize([(A,1)],(NY,NX),transform=T).astype(bool)
        c,r=(~T)*(xy[:,0],xy[:,1]); cov=ar[r.astype(int),c.astype(int)]
        if em.sum()>500 and em[r.astype(int),c.astype(int)].sum()>=5:
            fz=em|(g['Z'][10][0]); buf=ndimage.binary_dilation(fz,iterations=2); lb,m=ndimage.label(~buf&ar|(~buf&(g['hand']>=32)),np.ones((3,3))); sz=np.bincount(lb.ravel()); big=np.flatnonzero(sz>=100); sf=np.isin(lb,big[big>0])
            o=one(i,E,A,g,xy,em,sf,20,v3,v38); o['buildings_in_mapped_area']=int(cov.sum()); o['in_20m_zone_of_these']=int((g['Z'][20][0][r.astype(int),c.astype(int)]&em[r.astype(int),c.astype(int)]).sum()); o['in_30m_zone_of_these']=int((g['Z'][30][0][r.astype(int),c.astype(int)]&em[r.astype(int),c.astype(int)]).sum()); o['avail3']=v3; out['observed'][n]=o
        print(n,'\n  paths only',out['paths_only'][n],'\n  observed',out['observed'].get(n),flush=True)
    O=out['observed'].values(); out['observed_pooled']=dict(n=sum(o['n'] for o in O),a_not_c=sum(o['num_a_not_c'] for o in O)); print(out['observed_pooled']); json.dump(out,open(R+'/data/extra.json','w'),indent=1,default=float)
