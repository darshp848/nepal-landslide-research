"""Exploratory test A1 (protocol part 3) and odds ratios. Reads the maps; writes out/adviser.json and out/adviser_slopes.csv"""
import sys,os,json,csv; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *; import g5_controls as g5; from scipy.signal import fftconvolve; from scipy.stats import beta,rankdata; from scipy.optimize import brentq; from shapely.geometry import Polygon; from rasterio.features import rasterize; import rasterio
CAL=dict(slope=7.,asp=30.,elev=500.,glac=.25); NL=100; FR=json.load(open(F+'work/frames_all.json'))
def second_set(g,J,known):
    m=g['mask']; H,W=m.shape; r,c=np.nonzero(m); r0,c0=int(round(r.mean())),int(round(c.mean())); dr,dc=r-r0,c-c0; R=max(abs(dr).max(),abs(dc).max()); ker=np.zeros((2*R+1,2*R+1)); ker[dr+R,dc+R]=1; ker=ker[::-1,::-1]/len(r); f=lambda a:fftconvolve(np.nan_to_num(a).astype('f8'),ker,mode='same'); T=g['T0']; T0=rasterio.Affine(*T)
    ins=np.zeros((H,W),bool)
    for k in J['use']:
        if isinstance(FR.get(k),list) and len(FR[k])>=3: ins|=rasterize([Polygon(FR[k]).buffer(0)],(H,W),transform=T0).astype(bool)
    if not ins.any(): ins[:]=True
    Q=dict(slope=f(g['slope']),E=f(g['E']),N=f(g['N']),elev=f(g['dem']),glac=f(g['glac']),ins=f(ins)); v={k:x[r0,c0] for k,x in Q.items()}; asp=np.degrees(np.arctan2(Q['E'],Q['N'])); a0=np.degrees(np.arctan2(v['E'],v['N'])); da=abs((asp-a0+180)%360-180); yy,xx=np.mgrid[0:H,0:W]; dist=np.hypot((xx-c0)*J['px_e'],(yy-r0)*J['px_n'])/1000
    ok=(yy%2==r0%2)&(xx%2==c0%2)&(yy>=R)&(yy<H-R)&(xx>=R)&(xx<W-R)&(dist>=1.5)&(Q['elev']>1)&(Q['ins']>.99); rad=R*J['px_n']/1000
    for lo,la in known:
        kc=(lo-T[2])/T[0]; kr=(la-T[5])/T[4]
        if -30<kc<W+30 and -30<kr<H+30: ok&=np.hypot((xx-kc)*J['px_e'],(yy-kr)*J['px_n'])/1000>=.5+rad
    z=np.stack([abs(Q['slope']-v['slope'])/7.,da/30.,abs(Q['elev']-v['elev'])/500.,abs(Q['glac']-v['glac'])/.25]); d=np.sqrt((z**2).sum(0)); mx=z.max(0); occ=m.copy(); out=[]
    for widen in (1.,1.5):
        cand=np.flatnonzero(ok.ravel()&(mx.ravel()<=widen)); cand=cand[np.argsort(d.ravel()[cand],kind='stable')]
        for q in cand:
            if len(out)>=NL: break
            y,x=divmod(int(q),W); rr,cc=dr+y,dc+x
            if occ[rr,cc].any(): continue
            occ[rr,cc]=True; out.append(((rr,cc),widen,float(T[2]+(x+.5)*T[0]),float(T[5]+(y+.5)*T[4])))
        if len(out)>=NL: break
    return out
cp=lambda k,n:[0. if k==0 else float(beta.ppf(.025,k,n-k+1)),1. if k==n else float(beta.ppf(.975,k+1,n-k))]
def cond_or(S):
    """S: (case yes?, like slopes yes, like slopes n). Exact conditional odds ratio for matched sets."""
    I=[(bool(a),a+b,n+1) for a,b,n in S if 0<a+b<n+1]; k=sum(a for a,_,_ in I)
    if not I: return dict(odds_ratio=None,ci95=[0.,None],informative_sets=0)
    P=lambda th:[th*t/(th*t+(N-t)) for _,t,N in I]
    def dist(th):
        d=np.array([1.])
        for p in P(th): d=np.convolve(d,[1-p,p])
        return d
    g=lambda f:float(np.exp(brentq(f,-20,20))); mle=None if k==len(I) else 0. if k==0 else g(lambda x:sum(P(np.exp(x)))-k); lo=0. if k==0 else g(lambda x:dist(np.exp(x))[k:].sum()-.025); hi=None if k==len(I) else g(lambda x:dist(np.exp(x))[:k+1].sum()-.025)
    return dict(odds_ratio=mle if mle is not None else 'infinite',ci95=[lo,hi if hi is not None else 'infinite'],informative_sets=len(I),cases_yes=k)
state=lambda s:'not measurable' if not s['measurable'] else 'seen and moving' if s['flagged'] else 'seen and quiet'
def main():
    R=json.load(open(F+'work/cases_s4.json')); mat={r['id']:r['material'] for r in R}; RES=json.load(open(F+'out/results_raw.json')); known=json.load(open(F+'work/known_failures.json')); X={}; rows=[]
    for id in RES:
        g=np.load(f'{F}geom/{id}.npz'); J=json.load(open(f'{F}geom/{id}.json')); M=dict(np.load(f'{F}maps/{id}.npz')); g={k:g[k] for k in ('mask','slope','E','N','dem','glac','T0')}; sl=np.nan_to_num(g['slope']); lab={nm:flag(M['rA0'],M['sA0'],M['rC0'],M['sC0'],sl,sg,1.)[0] for nm,sg in (('flagged',1),('reversed',-1))}
        L=second_set(g,J,known); s=[g5.score(np.nonzero(g['mask']),M,0,lab,sl)]+[g5.score(l[0],M,0,lab,sl) for l in L]; ra=np.array([np.nan if x['rate_A'] is None else x['rate_A'] for x in s]); un=np.array([1-x['measurable_share_A'] for x in s]); n=len(s); k=np.isfinite(ra); pr=np.full(n,50.)
        if k.sum()>1: pr[k]=100*(rankdata(ra[k])-.5)/k.sum()
        pu=100*(rankdata(un)-.5)/n; sc=(pr+pu)/2; above=float((sc[1:]>sc[0]+1e-9).mean()+.5*(abs(sc[1:]-sc[0])<=1e-9).mean()) if n>1 else None
        X[id]=dict(material=mat[id],n_like=n-1,state=state(s[0]),unmeasured=float(un[0]),rank_rate=float(pr[0]),rank_unmeasured=float(pu[0]),score=float(sc[0]),share_of_like_slopes_above=above,top5=None if n<21 else bool(above<=.05),like_states={q:sum(state(x)==q for x in s[1:]) for q in('seen and moving','seen and quiet','not measurable')},like_unmeasured_mean=float(un[1:].mean()) if n>1 else None,like_top5=float(np.mean([((sc>v+1e-9).sum()+.5*((abs(sc-v)<=1e-9).sum()-1))/(n-1)<=.05 for v in sc[1:]])) if n>1 else None)
        for i,x in enumerate(s): rows.append(dict(case_id=id,material=mat[id],role='failed slope' if i==0 else 'like slope, coverage not matched',no=i or '',lon='' if i==0 else round(L[i-1][2],4),lat='' if i==0 else round(L[i-1][3],4),match_widened='' if i==0 else L[i-1][1]>1,state=state(x),share_not_measured=round(un[i],3),rate_A_cm_yr='' if not k[i] else round(ra[i],2),score=round(sc[i],1)))
        print(id,{a:(round(b,2) if isinstance(b,float) else b) for a,b in X[id].items()},flush=True)
    S=dict(cases=X)
    for nm in ('rock','all'):
        q=[x for x in X.values() if nm in('all',x['material']) and x['top5'] is not None]; k=sum(x['top5'] for x in q); n=len(q); ci=cp(k,n); S[nm]=dict(n=n,top5=k,share=k/n,exact95=ci,verdict='PASS' if k/n>=.3 and ci[0]>.05 else 'DROP' if k/n<=.1 else 'UNDECIDED',mean_score=float(np.mean([x['score'] for x in q])),mean_rank_unmeasured=float(np.mean([x['rank_unmeasured'] for x in q])),mean_rank_rate=float(np.mean([x['rank_rate'] for x in q])),like_slopes_top5=float(np.mean([x['like_top5'] for x in q])),mean_unmeasured_failed=float(np.mean([x['unmeasured'] for x in q])),mean_unmeasured_like=float(np.mean([x['like_unmeasured_mean'] for x in q])),like_states={a:sum(x['like_states'][a] for x in q) for a in('seen and moving','seen and quiet','not measurable')},failed_states={a:sum(x['state']==a for x in q) for a in('seen and moving','seen and quiet','not measurable')},
            odds_not_measurable=cond_or([(x['state']=='not measurable',x['like_states']['not measurable'],x['n_like']) for x in q]))
        C=[(RES[i]['case']['0']['flagged'],sum(c['s']['0']['flagged'] for c in RES[i]['controls'] if c['s']['0']['measurable']),sum(c['s']['0']['measurable'] for c in RES[i]['controls'])) for i in RES if nm in('all',mat[i]) and RES[i]['case']['0']['measurable'] and len(RES[i]['controls'])>=10]
        S[nm]['main_comparison_odds']=dict(sets=len(C),cases_flagged=sum(a for a,_,_ in C),controls_flagged=sum(b for _,b,_ in C),controls=sum(c for *_,c in C),**cond_or(C)); a=sum(x for x,_,_ in C); b=len(C)-a; c_=sum(y for _,y,_ in C); d=sum(z for *_,z in C)-c_; lo=np.log((a+.5)*(d+.5)/((b+.5)*(c_+.5))); se=np.sqrt(1/(a+.5)+1/(b+.5)+1/(c_+.5)+1/(d+.5)); S[nm]['main_comparison_odds']['pooled_half_added']=[float(np.exp(lo)),float(np.exp(lo-1.96*se)),float(np.exp(lo+1.96*se))]
    json.dump(S,open(F+'out/adviser.json','w'),indent=1); w=csv.DictWriter(open(F+'out/adviser_slopes.csv','w',newline=''),rows[0]); w.writeheader(); w.writerows(rows); print(json.dumps({k:S[k] for k in('rock','all')},indent=0))
if __name__=='__main__': main()
