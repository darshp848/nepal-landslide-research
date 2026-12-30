"""Pair-length test: speeds by pair length, control, closure, marks, splits, verdict per unit. Follows pairtest_rules.txt."""
import os,sys,json,pickle,numpy as np,pandas as pd; sys.path.insert(0,'./work/fc/code'); import fc_core as F; from fc_core import m
P=F.P; days=lambda p:(m.fm.days(p) if hasattr(m,'fm') else F.fm.days(p)); NB=300; MINP=30; WL,WM=4.2,6.7; rng=np.random.default_rng(5)
CL=dict(S=(0,24,42.),M=(36,60,10.5),L=(72,96,6.))
R=pd.read_pickle(P+'res/units_full.pkl'); CH=json.load(open(P+'pt/chains.json')); RES=[r for b in F.BLOCKS if os.path.exists(f'{P}pt/{b[0]}.pkl') for r in pickle.load(open(f'{P}pt/{b[0]}.pkl','rb'))]; FR={}
def frame(f,pairs):
    k=(f,len(pairs))
    if k in FR: return FR[k]
    d=np.array([F.fm.days(p) for p in pairs]); dt=np.array([m.yr(p[9:])-m.yr(p[:8]) for p in pairs]); ep=sorted({e for p in pairs for e in p.split('_')}); ie={e:i for i,e in enumerate(ep)}; I=np.array([[ie[p[:8]],ie[p[9:]]] for p in pairs]); r=np.random.default_rng(1); Mb=[np.ones(len(pairs))]
    for _ in range(NB): q=np.bincount(r.integers(0,len(ep),len(ep)),minlength=len(ep)); Mb.append((q[I[:,0]]*q[I[:,1]]).astype(float))
    mo=np.array([[int(p[4:6]),int(p[13:15])] for p in pairs]); su=((mo>=5)&(mo<=10)).all(1); wi=((mo>=11)|(mo<=4)).all(1); ix={p:i for i,p in enumerate(pairs)}
    ch=[([ix[q] for q in c],ix[p],dt[ix[p]]) for p,c in CH[f] if p in ix and all(q in ix for q in c)]
    V={c:np.linspace(-l,l,2*int(round(l/.1))+1) for c,(a,b,l) in CL.items()}; o=dict(d=d,dt=dt,Mb=np.stack(Mb),su=su,wi=wi,ch=ch,V=V,E={}); 
    for c,(a,b,l) in CL.items(): q=(d>=a)&(d<=b); o['q'+c]=q; o['E'][c]=np.exp(-1j*np.outer(V[c]*m.K4,dt[q])).astype('c8')
    FR[k]=o; return o
def speed(Z,W,s,fr,c,sea=None,boot=True):
    q=fr['q'+c]; z=Z[q]; w=W[q]>0; E=fr['E'][c]; Mb=fr['Mb'][:,q]
    if sea: k=fr[sea][q]; w&=k; z=np.where(k,z,0)
    if w.sum()<MINP: return (np.nan,)*3
    if not boot: Mb=Mb[:1]
    v=fr['V'][c][(E@(Mb*z).T.astype('c8')).real.argmax(0)]/max(s,.3)
    return (v[0],)+(tuple(np.percentile(v[1:],[2.5,97.5])) if boot else (np.nan,np.nan))
def closure(Z,W,s,n,fr):
    a=np.angle(Z); r=0j; T=0.; N=0
    for c,l,dt in fr['ch']:
        w=min(W[i] for i in c+[l])/n
        if w<=0: continue
        r+=w*np.exp(1j*(a[c].sum()-a[l])); T+=w*dt; N+=w
    return (np.nan,0) if N==0 or len(fr['ch'])<10 else (np.angle(r)/(T/N)/m.K4/max(s,.3),len(fr['ch']))
def row(Z,W,n,s,co,fr,seas=True):
    o=dict(n=n,sens=s,coh=co)
    for c in CL: o['v'+c],o['lo'+c],o['hi'+c]=speed(Z,W,s,fr,c)
    if seas:
        for k in ('su','wi'):
            for c in ('S','L'): o[f'v{c}_{k}']=speed(Z,W,s,fr,c,k,False)[0]
    o['clo'],o['nch']=closure(Z,W,s,n,fr); return o
def build():
    fl={};qt=[];pl=[]
    for r in RES:
        fr=frame(r['frame'],r['pairs'])
        for u,Z,W,n,s,co,sg in r['flag']:
            k=(u,r['frame'])
            if k in fl: a=fl[k]; t=a[2]+n; fl[k]=(a[0]+Z,a[1]+W,t,(a[3]*a[2]+s*n)/t,(a[4]*a[2]+co*n)/t,a[5]+sg,fr,r['block'])
            else: fl[k]=(Z,W,n,s,co,sg,fr,r['block'])
        for u,q,Z,W,n,s,co in r['quiet']: qt.append(dict(unit=u,quiet=q,frame=r['frame'],block=r['block'],**row(Z,W,n,s,co,fr)))
        for mode in ('rev','rand'):
            for x in r[mode]:
                if x[2] is not None: v,A,Z,W,n,s,co=x; pl.append(dict(mode=mode,true=v,area=A,frame=r['frame'],block=r['block'],**row(Z,W,n,s,co,fr)))
    f=[dict(unit=u,frame=fn,block=a[7],sg=a[5],**row(a[0],a[1],a[2],a[3],a[4],a[6])) for (u,fn),a in fl.items() if a[2]>=4]
    f,q,p=map(pd.DataFrame,(f,qt,pl)); 
    for n,d in (('flag',f),('quiet',q),('plant',p)): d['los']=d.vS*d.sens.clip(lower=.3); d.to_pickle(P+f'pt/t_{n}.pkl')
    return f,q,p
def feats(d): return np.column_stack([np.log(d.los.clip(lower=.2))/.15,np.log(d.n)/.5,d.sens/.15,d.coh/.08])
def match(U,Pl,c,lim,sfx=''):
    """15 nearest found plants under the same wrap limit; returns index lists into Pl (None where the unit itself is out)."""
    g=Pl[(Pl.los>0)&(Pl.los<=lim)&Pl['v'+c+sfx].notna()&Pl['vS'+sfx].notna()&(Pl['vS'+sfx]>0)]; Fp=feats(g); out=[]
    for x,l in zip(feats(U),U.los): out.append(g.index.values[np.argsort(((Fp-x)**2).sum(1))[:15]] if 0<l<=lim else None)
    return out
def ratio(U,Pl,c='L',lim=WL,sfx='',nb=2000):
    """median LONG/SHORT of units, of their matched plants, and the quotient, with ranges from 0.1 degree cells."""
    k=(U.los>0)&(U.los<=lim)&U['v'+c+sfx].notna()&(U['vS'+sfx]>0); D=U[k]
    if len(D)<5: return dict(n=int(len(D)))
    M_=match(D,Pl,c,lim,sfx); ru=(D['v'+c+sfx]/D['vS'+sfx]).values; rp=np.stack([(Pl.loc[i,'v'+c+sfx]/Pl.loc[i,'vS'+sfx]).values for i in M_]); cell=(np.floor(R.lon.values[D.unit]/.1)*1000+np.floor(R.lat.values[D.unit]/.1)).astype(int); uc=np.unique(cell); w=[np.flatnonzero(cell==x) for x in uc]; r=np.random.default_rng(3); B=[]
    for _ in range(nb): i=np.concatenate([w[j] for j in r.integers(0,len(uc),len(uc))]); a=np.median(ru[i]); b=np.median(rp[i]); B.append((a,b,a/b))
    B=np.percentile(np.array(B),[2.5,97.5],axis=0); a,b=np.median(ru),np.median(rp); ci=lambda j:[round(float(x),2) for x in B[:,j]]
    return dict(n=int(len(D)),ratio=round(float(a),3),ratio_ci=ci(0),control=round(float(b),3),control_ci=ci(1),quotient=round(float(a/b),3),quotient_ci=ci(2),short=round(float(D['vS'+sfx].median()),2),long=round(float(D['v'+c+sfx].median()),2),control_long=round(float(np.median(np.concatenate([Pl.loc[i,'v'+c+sfx] for i in M_]))),2))
def still(U,Pl,c='L',lim=WL):
    k=(U.los>0)&(U.los<=lim)&U['v'+c].notna(); D=U[k].copy(); M_=match(D,Pl,c,lim); cr=np.array([np.median(Pl.loc[i,'v'+c]/Pl.loc[i,'vS']) for i in M_]); half=(D['hi'+c]-D['lo'+c])/2; me=half<D.vS*cr; ok=me&(D['lo'+c]>0); hp=(Pl.loc[np.concatenate(M_)]); hm=(hp['hi'+c]-hp['lo'+c])/2<hp.vS*np.repeat(cr,15); return dict(n=int(len(D)),measurable=int(me.sum()),still=int(ok.sum()),share=round(float(ok.sum()/max(me.sum(),1)),3),up_significant=int((me&(D['hi'+c]<0)).sum()),control_share=round(float((hm&(hp['lo'+c]>0)).sum()/max(hm.sum(),1)),3))
def cellci(v,u,nb=2000):
    k=np.isfinite(v); v=v[k]; u=u[k]; cell=(np.floor(R.lon.values[u]/.1)*1000+np.floor(R.lat.values[u]/.1)).astype(int); uc=np.unique(cell); w=[np.flatnonzero(cell==x) for x in uc]; r=np.random.default_rng(3); B=[np.median(v[np.concatenate([w[j] for j in r.integers(0,len(uc),len(uc))])]) for _ in range(nb)]; return dict(n=int(k.sum()),median=round(float(np.median(v)),2),ci=[round(float(x),2) for x in np.percentile(B,[2.5,97.5])])
def verdict(U,Pl):
    out=[]; ML=match(U,Pl,'L',WL); MM=match(U,Pl,'M',WM)
    for i,x in enumerate(U.itertuples()):
        o=dict(unit=x.unit,basis='',expected=np.nan,pairtest='cannot tell',why='')
        for c,mt,nm in (('L',ML[i],'72-96 days'),('M',MM[i],'36-60 days')):
            if mt is None: continue
            v,lo,hi=getattr(x,'v'+c),getattr(x,'lo'+c),getattr(x,'hi'+c)
            if not np.isfinite(v): o['why']='too few pairs'; break
            e=x.vS*np.median(Pl.loc[mt,'v'+c]/Pl.loc[mt,'vS']); o.update(basis=nm,expected=e); o['pairtest']='fails' if hi<.7*e else 'passes' if lo>0 else 'cannot tell'; o['why']={'fails':'long pairs clearly slower than real motion would be','passes':'still moves downslope in long pairs','cannot tell':'too noisy in long pairs'}[o['pairtest']]; break
        else: o['why']='too fast for long pairs (phase would wrap)' if x.los>0 else 'no downslope speed in short pairs'
        out.append(o)
    return pd.DataFrame(out)
def main():
    f,q,p=build(); best=pickle.load(open(P+'pt/best.pkl','rb')); U=f[[best.get(u,(None,))[0]==fr for u,fr in zip(f.unit,f.frame)]].reset_index(drop=True); A=R.loc[U.unit]
    for c in ('ice_free','block_trustworthy','ground','aspect_deg','old_was_unsearched','flagged_p1','flagged_p2','lon','lat','unit_id','speed_all_cm_per_yr'): U[c]=A[c].values
    asc=A[['f_all_085A','f_all_012A']].any(axis=1).values; de=A[['f_all_019D','f_all_121D']].any(axis=1).values; U['strong']=(U.ground=='rock or soil slope')&asc&de&U.flagged_p1&U.flagged_p2&U.ice_free; U['north']=np.cos(np.radians(U.aspect_deg))>0
    pr=p[p['mode']=='rev'].reset_index(drop=True); pn=p[p['mode']=='rand'].reset_index(drop=True); T=U[U.ice_free&U.block_trustworthy]; O={}
    O['counts']=dict(units_with_pixels=len(U),main=len(T),main_would_wrap_long=int((T.los>WL).sum()),main_would_wrap_middle=int((T.los>WM).sum()),plants_found_reversed=len(pr),plants_found_random=len(pn),quiet=len(q)); O['long']=ratio(T,pr); O['middle']=ratio(T,pr,'M',WM); O['still']=still(T,pr); O['still_middle']=still(T,pr,'M',WM); O['long_random_control']=ratio(T,pn); O['still_random_control']=still(T,pn); O['middle_random_control']=ratio(T,pn,'M',WM)
    qk=q[q.unit.isin(T.unit)]; O['quiet_speed']={c:cellci(qk['v'+c].values,qk.quiet.values) for c in CL}; O['flag_speed_all']={c:cellci(T['v'+c].values,T.unit.values) for c in CL}
    O['closure']=dict(flagged=cellci(T.clo.values,T.unit.values),flagged_no_wrap=cellci(T[T.los<=WL].clo.values,T[T.los<=WL].unit.values),quiet=cellci(qk.clo.values,qk.quiet.values),planted_random=round(float(pn.clo.median()),2),planted_reversed=round(float(pr.clo.median()),2))
    S={}; sub=dict(north=T.north,south=~T.north,strong=T.strong,**{g:T.ground==g for g in T.ground.unique()},**{b:T.block==b for b in sorted(T.block.unique())},**{fr:T.frame==fr for fr in sorted(T.frame.unique())},towards=T.sg>0,away=T.sg<0)
    for n,k in sub.items(): S[n]=dict(ratio(T[k],pr),still=still(T[k],pr) if ((T[k].los>0)&(T[k].los<=WL)).sum()>4 else None,closure=cellci(T[k].clo.values,T[k].unit.values) if k.sum()>4 else None)
    for n in ('su','wi'): S['May-Oct' if n=='su' else 'Nov-Apr']=ratio(T,pr,sfx='_'+n)
    O['splits']=S; r_,s_=O['long']['quotient'],O['still']['share']; O['verdict']='HOLDS' if r_>=.7 and s_>=.6 else 'MOSTLY ERROR' if r_<.4 else 'PARTLY'
    Vd=verdict(U,pr); U=U.merge(Vd,on='unit'); T8=U[U.old_was_unsearched&U.block_trustworthy]; O['pairtest_of_811']=T8.pairtest.value_counts().to_dict(); O['pairtest_strong']=U[U.strong].pairtest.value_counts().to_dict()
    vp=verdict(pr.assign(unit=np.arange(len(pr))),pr); O['pairtest_of_planted_reversed']=vp.pairtest.value_counts(normalize=True).round(3).to_dict(); vn=verdict(pn.assign(unit=np.arange(len(pn))),pn); O['pairtest_of_planted_random']=vn.pairtest.value_counts(normalize=True).round(3).to_dict()
    U.to_pickle(P+'pt/units.pkl'); json.dump(O,open(P+'pt/pairtest_result.json','w'),indent=1,default=str); print(json.dumps(O,indent=1,default=str))
if __name__=='__main__': main()
