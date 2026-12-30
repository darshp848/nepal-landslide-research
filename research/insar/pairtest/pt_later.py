"""Checks added after the marks: (a) units too fast for the plain LONG test, with the trial range (12 cm/yr wide, line of sight) centred on half the SHORT speed; (b) pairs of 100-200 days."""
import sys; sys.path.insert(0,'./work/fc/pt'); import json,pickle,os,numpy as np,pandas as pd; import pt_analyse as A; from pt_analyse import F,m,R,P
U=pd.read_pickle(P+'pt/units.pkl'); T=U[U.ice_free&U.block_trustworthy].set_index('unit'); O={}
def lng(Z,W,s,los,fr,lo=72,hi=96,half=6.,centre=None):
    q=(fr['d']>=lo)&(fr['d']<=hi)&(W>0)
    if q.sum()<30: return np.nan
    c=los/2 if centre is None else centre; V=np.linspace(c-half,c+half,2*int(half/.05)+1); return V[(np.exp(-1j*np.outer(V*m.K4,fr['dt'][q]))@Z[q]).real.argmax()]/max(s,.3)
def med(x,y,k=15):      # ratio of units against 15 matched plants
    Fp=A.feats(y); r=np.concatenate([y.r.values[np.argsort(((Fp-f)**2).sum(1))[:k]] for f in A.feats(x)]); a,b=float(x.r.median()),float(np.median(r)); return dict(n=len(x),ratio=round(a,2),control=round(b,2),quotient=round(a/b,2))
def run(which):
    un={};pl=[]
    for b in F.BLOCKS:
        f=f'{P}pt/{which}{b[0]}.pkl'
        if not os.path.exists(f): continue
        for r in pickle.load(open(f,'rb')):
            fr=A.frame(r['frame'],r['pairs'])
            for u,Z,W,n,s,co,sg in r['flag']:
                if u in T.index and T.frame[u]==r['frame']:
                    if u in un: a=un[u]; un[u]=(a[0]+Z,a[1]+W,fr)
                    else: un[u]=(Z,W,fr)
            for x in r['rev']:
                if x[2] is not None: v,Ar,Z,W,n,s,co=x; vs=A.speed(Z,W,s,fr,'S',None,False)[0]; pl.append((Z,W,n,s,co,vs,vs*max(s,.3),fr))
    return un,pl
def main():
    un,pl=run(''); d=pd.DataFrame([dict(unit=u,n=T.n[u],sens=T.sens[u],coh=T.coh[u],los=T.los[u],r=lng(Z,W,T.sens[u],T.los[u],fr)/T.vS[u]) for u,(Z,W,fr) in un.items()]).dropna(); p=pd.DataFrame([dict(n=n,sens=s,coh=co,los=l,r=lng(Z,W,s,l,fr)/vs) for Z,W,n,s,co,vs,l,fr in pl if vs>0]).dropna()
    for nm,a,b in (('slow_check',0,4.2),('4.2-6.7',4.2,6.7),('6.7-10',6.7,10.),('all_to_10',0,10.)): O['long_centred_'+nm]=med(d[(d.los>a)&(d.los<=b)],p[(p.los>a)&(p.los<=b)])
    d.to_pickle(P+'pt/later_long.pkl')
    if os.path.isdir(P+'pt/vl') and any(x.startswith('B') and x.endswith('.pkl') for x in os.listdir(P+'pt/vl')):
        un,pl=run('vl/'); x=[]
        for u,(Z,W,fr) in un.items():
            if 0<T.los[u]<=4.2: a=lng(Z,W,T.sens[u],0,fr,72,96,6.,0.); x.append(dict(unit=u,n=T.n[u],sens=T.sens[u],coh=T.coh[u],los=a*max(T.sens[u],.3),vL=a,vVL=lng(Z,W,T.sens[u],0,fr,100,200,3.,0.),vS=T.vS[u]))
        x=pd.DataFrame(x).dropna(); y=[]
        for Z,W,n,s,co,vs,l,fr in pl:
            if np.isnan(vs) or 0<l<=4.2: a=lng(Z,W,s,0,fr,72,96,6.,0.); y.append(dict(n=n,sens=s,coh=co,los=a*max(s,.3),vL=a,vVL=lng(Z,W,s,0,fr,100,200,3.,0.)))
        y=pd.DataFrame(y).dropna()
        for e in (x,y): e['r']=e.vVL/e.vL
        x=x[(x.los<=2.2)&(x.vL!=0)]; y=y[(y.los<=2.2)&(y.vL!=0)]; O['very_long']=dict(med(x,y),short=round(float(x.vS.median()),2),long=round(float(x.vL.median()),2),very_long=round(float(x.vVL.median()),2),plants=len(y),frames=T.frame[x.unit].value_counts().to_dict(),downslope=round(float((x.vVL>0).mean()),2))
    json.dump(O,open(P+'pt/later.json','w'),indent=1); print(json.dumps(O,indent=1))
main()
