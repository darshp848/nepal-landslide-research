"""Matched controls and scores. Same outline shape moved about the same window; matching uses terrain, glacier share and coverage only, never a rate. Writes out/results_raw.json"""
import sys,os,json; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *
from scipy.signal import fftconvolve
CAL=dict(slope=7.,asp=30.,elev=500.,glac=.25,cov=.25); NC=30; KM=dict(min_dist=1.5,known=.5)
def score(idx,M,k,lab,slope):
    r,c=idx; rA=M[f'rA{k}'][r,c]; rC=M[f'rC{k}'][r,c]; mA=np.isfinite(rA); mC=np.isfinite(rC); n=len(r); o=dict(npx=n,measurable_share_A=float(mA.mean()),measurable=bool(mA.sum()>=4 and mA.mean()>=.25),measurable_AorC=bool((mA|mC).sum()>=4 and (mA|mC).mean()>=.25))
    for nm in lab:
        hit=lab[nm][r,c]>0; o[nm]=bool(hit.sum()>0 and (hit.sum()>=.25*max(mA.sum(),1) or hit.sum()>=4)); o[nm+'_px']=int(hit.sum())
    with np.errstate(all='ignore'):
        o.update(rate_A=float(np.mean(rA[mA])) if mA.any() else None,sigma_A=float(np.median(M[f'sA{k}'][r,c][mA])) if mA.any() else None,rate_C=float(np.mean(rC[mC])) if mC.any() else None); d=M[f'd{k}'][r,c]; q=np.isfinite(d); o['change']=float(np.mean(d[q])) if q.mean()>=.25 else None
    return o
def controls(id,g,J,M,known):
    m=g['mask']; H,W=m.shape; r,c=np.nonzero(m); r0,c0=int(round(r.mean())),int(round(c.mean())); dr,dc=r-r0,c-c0; R=max(abs(dr).max(),abs(dc).max()); ker=np.zeros((2*R+1,2*R+1)); ker[dr+R,dc+R]=1; ker=ker[::-1,::-1]/len(r); f=lambda a:fftconvolve(np.nan_to_num(a).astype('f8'),ker,mode='same')
    # fftconvolve with the flipped footprint = mean over the footprint placed with its centre on each pixel
    fin=np.isfinite(M['rA0']); Q=dict(slope=f(g['slope']),E=f(g['E']),N=f(g['N']),elev=f(g['dem']),glac=f(g['glac']),cov=f(fin)); v={k:x[r0,c0] for k,x in Q.items()}
    asp=np.degrees(np.arctan2(Q['E'],Q['N'])); a0=np.degrees(np.arctan2(v['E'],v['N'])); da=abs((asp-a0+180)%360-180); pe,pn=J['px_e'],J['px_n']; yy,xx=np.mgrid[0:H,0:W]; dist=np.hypot((xx-c0)*pe,(yy-r0)*pn)/1000
    ok=(yy%2==r0%2)&(xx%2==c0%2)&(yy>=R)&(yy<H-R)&(xx>=R)&(xx<W-R)&(dist>=KM['min_dist'])&(Q['cov']>=max(.25,4/len(r))-1e-6)&(Q['elev']>1)
    T=g['T0']; rad=R*pn/1000
    for lo,la in known:
        kc=(lo-T[2])/T[0]; kr=(la-T[5])/T[4]
        if -30<kc<W+30 and -30<kr<H+30: dd=np.hypot((xx-kc)*pe,(yy-kr)*pn)/1000; ok&=dd>=KM['known']+rad
    z=np.stack([abs(Q['slope']-v['slope'])/CAL['slope'],da/CAL['asp'],abs(Q['elev']-v['elev'])/CAL['elev'],abs(Q['glac']-v['glac'])/CAL['glac'],abs(Q['cov']-v['cov'])/CAL['cov']]); d=np.sqrt((z**2).sum(0)); mx=z.max(0); occ=m.copy(); out=[]
    for widen in (1.,1.5):
        cand=np.flatnonzero(ok.ravel()&(mx.ravel()<=widen)); cand=cand[np.argsort(d.ravel()[cand],kind='stable')]
        for q in cand:
            if len(out)>=NC: break
            y,x=divmod(int(q),W); rr,cc=dr+y,dc+x
            if occ[rr,cc].any(): continue
            occ[rr,cc]=True; out.append(dict(idx=(rr,cc),widen=widen,dist_match=float(d[y,x]),lon=float(T[2]+(x+.5)*T[0]),lat=float(T[5]+(y+.5)*T[4]),slope=float(Q['slope'][y,x]),aspect=float(asp[y,x]%360),elev=float(Q['elev'][y,x]),glac=float(Q['glac'][y,x]),cov=float(Q['cov'][y,x])))
        if len(out)>=NC: break
    return out,{k:float(x) for k,x in v.items()},int((ok&(mx<=1)).sum())
def main(ids):
    known=json.load(open(F+'work/known_failures.json')); fn=F+'out/results_raw.json'; RES=json.load(open(fn)) if os.path.exists(fn) else {}
    for id in ids:
        if not os.path.exists(f'{F}maps/{id}.npz'): continue
        g=np.load(f'{F}geom/{id}.npz'); J=json.load(open(f'{F}geom/{id}.json')); M=dict(np.load(f'{F}maps/{id}.npz')); g={k:g[k] for k in ('mask','slope','E','N','dem','glac','T0')}; sl=np.nan_to_num(g['slope']); L={}
        for k in (0,1,2): L[k]={nm:flag(M[f'rA{k}'],M[f'sA{k}'],M[f'rC{k}'],M[f'sC{k}'],sl,sg,kk)[0] for nm,sg,kk in (('flagged',1,1.),('reversed',-1,1.),('flagged_loose',1,.75),('reversed_loose',-1,.75))}
        idx=np.nonzero(g['mask']); X=dict(case={k:score(idx,M,k,L[k],sl) for k in L},frames={k:[str(x) for x in M[f'frames{k}']] for k in L},controls=[]); out_=~g['mask']
        X['window']={k:{nm:int(len(np.unique(L[k][nm][out_]))-1) for nm in L[k]} for k in L}
        if X['case'][0]['measurable']:
            C,v,nel=controls(id,g,J,M,known); X['target']=v; X['n_eligible_positions']=nel
            for c in C: i=c.pop('idx'); c['s']={k:score(i,M,k,L[k],sl) for k in L}; X['controls'].append(c)
        RES[id]=X; json.dump(RES,open(fn,'w')); c=X['case'][0]; print(id,'measurable',c['measurable'],round(c['measurable_share_A'],2),'controls',len(X['controls']),flush=True)
if __name__=='__main__': main(sys.argv[1:])
