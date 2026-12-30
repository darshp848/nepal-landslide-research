"""airtest: does the 72-96 day speed follow height, season or a single year? Follows airtest_rules.txt."""
import sys,json,pickle,os; sys.path.insert(0,'./work/fc/pt'); import numpy as np,pandas as pd,pt_analyse as A; from scipy.stats import spearmanr; from pt_analyse import F,m,R,P
S=pd.read_csv(P+'deliver2/states.csv',low_memory=False); U=pd.read_pickle(P+'pt/units.pkl').set_index('unit'); in8=S.in_811.values; G,ids=F.grid()
LA=[u for u in U.index if in8[u] and U.basis[u]=='72-96 days']; S233=[u for u in LA if U.pairtest[u]=='passes']; assert len(S233)==233
days=F.fm.days
# ---- height of patch minus height of its reference
W2={}
def w2(f):
    if f not in W2:
        a=json.load(open(f'{P}ifg/{f}/align.json')); a.update(json.load(open(f'{P}pt/align_{f}.json'))); q=[p for p in a if 72<=days(p)<=96]; s=np.zeros((F.HH,F.WW),'f8')
        for p in q: s+=np.roll(np.load(f'{P}ifg/{f}/{p}.npz')['c'],a[p][0],(0,1)).astype('f4')**2
        W2[f]=(s/len(q)/255**2).astype('f4')
    return W2[f]
OP={}
def blk(b):
    if b not in OP: OP.clear(); OP[b]=pickle.load(open(f'{P}out/{b}.pkl','rb'))
    return OP[b]
FL={}; QH=[]
for r in sorted(A.RES,key=lambda r:r['block']):
    O=blk(r['block']); y0,y1,x0,x1=O['ext']; e=O['geo'][r['L']]; w=np.where(e['has']&~e['ice'],w2(r['frame'])[y0:y1,x0:x1],0).astype('f4'); h=e['h'].astype('f4'); h0=float(h[w>0].mean()); hr=m.G(w*(h-h0),15)/np.maximum(m.G(w,15),1e-9)+h0; d=h-hr; g=G[y0:y1,x0:x1]; fr=A.frame(r['frame'],r['pairs'])
    fl=np.any([O['flag']['all','down',r['L']][me] for me in ('S1','S2')],0); sr=O['srch'][r['L']]; sg=e['sg']
    for u,Z,W,n,s,co,sgs in r['flag']:
        if u in U.index and U.frame[u]==r['frame'] and u in set(LA):
            M=fl&(g==u+1); assert M.sum()==n; x=(Z,W,n,s*n,float(d[M].sum()),sgs)
            if u in FL: a=FL[u]; FL[u]=tuple(i+j for i,j in zip(a[:6],x))+(fr,)
            else: FL[u]=x+(fr,)
    for (fu,qu,Z,W,n,s,co) in r['quiet']:
        if fu not in set(LA): continue
        yy,xx=np.nonzero(sr&(g==qu+1)); i=np.random.default_rng(fu*7+qu).integers(len(yy)); k=np.argsort((yy-yy[i])**2+(xx-xx[i])**2,kind='stable')[:n]; QH.append(dict(unit=qu,fu=fu,n=n,sens=s,dh=float(d[yy[k],xx[k]].mean()),sg=float(np.sign(sg[yy[k],xx[k]].sum())),vL=A.speed(Z,W,s,fr,'L',None,False)[0]))
def rng_speed(Z,W,s,fr,keep):
    q=fr['qL']&keep&(W>0)
    if q.sum()<30: return (np.nan,)*3+(int(q.sum()),)
    v=fr['V']['L'][(fr['E']['L'][:,keep[fr['qL']]&(W>0)[fr['qL']]]@(fr['Mb'][:,q]*Z[q]).T.astype('c8')).real.argmax(0)]/max(s,.3); return float(v[0]),*[float(x) for x in np.percentile(v[1:],[2.5,97.5])],int(q.sum())
rows=[]; 
for r in A.RES:
    A.frame(r['frame'],r['pairs'])['pairs']=r['pairs']
for u,(Z,W,n,sn,dn,sgs,fr) in FL.items():
    s=sn/n; pr=fr['pairs']; ys=np.array([[int(p[:4]),int(p[9:13])] for p in pr]); al=np.ones(len(pr),bool); o=dict(unit=u,n=n,sens=s,dh=dn/n,sg=float(np.sign(sgs)),in233=u in set(S233)); o['vL'],o['loL'],o['hiL'],o['nL']=rng_speed(Z,W,s,fr,al)
    for k,q in (('same',fr['su']|fr['wi']),('su',fr['su']),('wi',fr['wi'])): o['v_'+k],o['lo_'+k],o['hi_'+k],o['n_'+k]=rng_speed(Z,W,s,fr,q)
    lo=[];few=0;worst=None
    for y in range(2015,2026):
        v=rng_speed(Z,W,s,fr,~(ys==y).any(1))
        if np.isnan(v[0]): few+=1
        else:
            if worst is None or v[1]<worst[1]: worst=(y,v[1],v[0])
            lo.append(v[1])
    o.update(few=few,loyo_low=min(lo) if lo else np.nan,loyo_worst_year=worst[0] if worst else np.nan,survives=few==0 and min(lo)>0,loyo_no_few_ok=bool(lo) and min(lo)>0); rows.append(o)
D=pd.DataFrame(rows); Q=pd.DataFrame(QH); D.to_pickle(P+'at/flag.pkl'); Q.to_pickle(P+'at/quiet.pkl'); chk=np.nanmax(abs(D.vL.values-U.vL[D.unit].values)); print('largest difference from pairtest speeds',chk)
# ---- statistics
def cells(u): c=(np.floor(R.lon.values[u]/.1)*1000+np.floor(R.lat.values[u]/.1)).astype(int); return [np.flatnonzero(c==x) for x in np.unique(c)]
def boot(d,fn,nb=2000):
    w=cells(d.unit.values); r=np.random.default_rng(3); v=np.array([fn(d.iloc[np.concatenate([w[j] for j in r.integers(0,len(w),len(w))])]) for _ in range(nb)],float); return [round(float(x),3) for x in fn(d)] if np.ndim(fn(d)) else round(float(fn(d)),3), np.nanpercentile(v,[2.5,97.5],axis=0)
def three(d):
    a=d.vL.values; h=d.dh.values; q=[np.median(a[k]) if k.any() else np.nan for k in (h>50,abs(h)<=50,h<-50)]; sl=np.polyfit(h/100,a,1)[0]; rk=spearmanr(h,a)[0]; return q+[q[2]/q[0] if q[0] else np.nan,sl,rk]
NM=('above','level','below','ratio_below_above','growth_cm_per_yr_per_100m','spearman'); O={}
for nm,d in (('the233',D[D.in233]),('A_all_measured_811',D),('B_quiet',Q[Q.fu.isin(S233)]),('B_quiet_all',Q)):
    d=d[d.vL.notna()].reset_index(drop=True); v,c=boot(d,three); O[nm]=dict(n=len(d),n_above=int((d.dh>50).sum()),n_level=int((abs(d.dh)<=50).sum()),n_below=int((d.dh<-50).sum()),dh_quantiles=[round(float(x)) for x in d.dh.quantile([.05,.25,.5,.75,.95])],**{k:dict(value=v[i],range=[round(float(c[0][i]),3),round(float(c[1][i]),3)]) for i,k in enumerate(NM)})
q=Q[Q.fu.isin(S233)].reset_index(drop=True); q['los']=q.vL*q.sens.clip(lower=.3)*q.sg; ls=lambda d:[np.polyfit(d.dh/100,d.los,1)[0],np.median(d.los)]; v,c=boot(q,ls); O['quiet_line_of_sight']=dict(slope_per_100m=v[0],range=[round(float(x),3) for x in c[:,0]],median=v[1]); k0,k1,k2=v[0],c[0][0],c[1][0]
for nm,k in (('air',k0),('air1',k1),('air2',k2)): D[nm]=k*D.dh/100*D.sg/D.sens.clip(lower=.3)
D['air_worst']=D[['air1','air2']].max(axis=1); T=D[D.in233]; O['air_estimate']=dict(median_abs=round(float(T.air.abs().median()),3),p95_abs=round(float(T.air.abs().quantile(.95)),3),share_of_speed_median=round(float((T.air.abs()/T.vL).median()),3),worst_case_over_half_speed=int((T.air_worst>.5*T.vL).sum()))
for nm,d in (('the233',T),('A_all_measured_811',D)):
    z={}
    for k in ('same','su','wi'): a=d[d['v_'+k].notna()]; z[k]=dict(measurable=len(a),downslope=int((a['v_'+k]>0).sum()),clearly=int((a['lo_'+k]>0).sum()),median=round(float(a['v_'+k].median()),2) if len(a) else None,same_units_all_pairs=round(float(a.vL.median()),2) if len(a) else None)
    O['season_'+nm]=z; O['leave_one_year_'+nm]=dict(n=len(d),survive=int(d.survives.sum()),share=round(float(d.survives.mean()),3),too_few_pairs_in_some_year=int((d.few>0).sum()),of_these_fine_in_other_years=int(((d.few>0)&d.loyo_no_few_ok).sum()),worst_year=d[~d.survives].loyo_worst_year.value_counts().to_dict())
r_=O['the233']['ratio_below_above']['value']; sh=O['leave_one_year_the233']['share']; ab,be=O['the233']['above']['value'],O['the233']['below']['value']; O['verdict']='LIKELY AIR' if ab*be<=0 or r_<.3 else 'REMAINING MOTION HOLDS' if r_>=.6 and sh>=.6 else 'PARTLY'
D['airtest']=''; k=D.in233; ps=D.survives&(D.loL-D.air_worst.clip(lower=0)>0); D.loc[k,'airtest']=np.where(ps[k],'passes',np.where(D.few[k]>0,'cannot tell','fails')); O['airtest_units']=D[k].airtest.value_counts().to_dict(); D.to_pickle(P+'at/flag.pkl'); json.dump(O,open(P+'at/airtest_result.json','w'),indent=1,default=str); print(json.dumps(O,indent=1,default=str))
