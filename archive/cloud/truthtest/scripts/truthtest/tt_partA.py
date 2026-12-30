"""truthtest part A: uphill-flagged units through the unchanged pairtest and leave-one-year-out, sign turned round (+ = uphill). Follows truthtest_rules.txt."""
import sys,json,pickle; sys.path.insert(0,'./work/fc/pt'); import numpy as np,pandas as pd,pt_analyse as A; from pt_analyse import R,P
BL='B00 B01 B02 B03 B04 B11 B12 B13 B14'.split(); fl={}
for b in BL:
    for r in pickle.load(open(f'{P}tt/up_{b}.pkl','rb')):
        fr=A.frame(r['frame'],r['pairs']); fr['pairs']=r['pairs']
        for u,Z,W,n,s,co in r['up']:
            k=(u,r['frame'])
            if k in fl: a=fl[k]; t=a[2]+n; fl[k]=(a[0]+Z,a[1]+W,t,(a[3]*a[2]+s*n)/t,(a[4]*a[2]+co*n)/t,fr,r['block'])
            else: fl[k]=(Z,W,n,s,co,fr,r['block'])
rev=set(np.flatnonzero(R.reversed_all.values)); best={}
for (u,f),a in fl.items():
    if u in rev and a[2]>=4 and (u not in best or a[2]*a[3]>best[u][1]): best[u]=(f,a[2]*a[3])
print('uphill units',len(rev),'with a usable look',len(best),'missing',sorted(rev-set(best)))
U=pd.DataFrame([dict(unit=u,frame=f,block=fl[u,f][6],**A.row(*fl[u,f][:5],fl[u,f][5])) for u,(f,_) in sorted(best.items())]); U['los']=U.vS*U.sens.clip(lower=.3)
pl=pd.read_pickle(P+'pt/t_plant.pkl'); pr=pl[pl['mode']=='rev'].reset_index(drop=True); pn=pl[pl['mode']=='rand'].reset_index(drop=True)
U=U.merge(A.verdict(U,pr),on='unit'); U['pairtest_random_control']=A.verdict(U.drop(columns=['basis','expected','pairtest','why']),pn).pairtest.values
def rs(Z,W,s,fr,keep):
    q=fr['qL']&keep&(W>0)
    if q.sum()<30: return (np.nan,)*3
    v=fr['V']['L'][(fr['E']['L'][:,keep[fr['qL']]&(W>0)[fr['qL']]]@(fr['Mb'][:,q]*Z[q]).T.astype('c8')).real.argmax(0)]/max(s,.3); return (float(v[0]),*[float(x) for x in np.percentile(v[1:],[2.5,97.5])])
sv=[];ll=[]
for x in U.itertuples():
    a=fl[x.unit,x.frame]; fr=a[5]; ys=np.array([[int(p[:4]),int(p[9:13])] for p in fr['pairs']]); L=[rs(a[0],a[1],a[3],fr,~(ys==y).any(1))[1] for y in range(2015,2026)]; sv.append(not np.isnan(L).any() and min(L)>0); ll.append(np.nanmin(L) if not np.isnan(L).all() else np.nan)
U['survives']=sv; U['loyo_low']=ll
for c in ('unit_id','lon','lat','ice_free','block_trustworthy','old_was_unsearched','ground','rock_glacier_share','flagged_all','X_all'): U[c]=R[c].values[U.unit]
U.to_pickle(P+'tt/uphill_units.pkl'); print(U[['unit','frame','n','sens','coh','vS','vM','vL','loL','hiL','los','basis','expected','pairtest','pairtest_random_control','survives','loyo_low','ice_free','old_was_unsearched','ground','flagged_all']].round(2).to_string())
D=pd.read_pickle(P+'pt/units.pkl'); at=pd.read_pickle(P+'at/flag.pkl').set_index('unit'); D['survives']=D.unit.map(at.survives).fillna(False).astype(bool)
# leave-one-year-out for downhill units outside the 811 is not in airtest: only the 811 subsets carry the last step
S3=pd.read_csv(P+'deliver3/states.csv',low_memory=False); assert (S3.unit_id.values==R.unit_id.values).all()
# units flagged downhill but without 4 flagged pixels of S1/S2 in one look never reached the pairtest: they are counted as flagged and 'cannot tell', as before
XT=[dict(unit=i,basis='',pairtest='cannot tell',survives=False,**{c:R[c].values[i] for c in ('lon','lat','ice_free','block_trustworthy','old_was_unsearched')}) for i in np.flatnonzero(R.flagged_all.values) if i not in set(D.unit)]; D=pd.concat([D,pd.DataFrame(XT)],ignore_index=True)
def steps(d): L=d.basis=='72-96 days'; p=d.pairtest=='passes'; return dict(flagged=len(d),measured_long=int(L.sum()),fails_any=int((d.pairtest=='fails').sum()),cannot_tell=int((d.pairtest=='cannot tell').sum()),pass_any=int(p.sum()),pass_long=int((L&p).sum()),survive=int((L&p&d.survives).sum()))
def cell(d): return (np.floor(d.lon/.1)*1000+np.floor(d.lat/.1)).astype(int).values
O={}
for nm,f in dict(like_the_811=lambda d:d.old_was_unsearched&d.block_trustworthy,like_the_811_ice_free=lambda d:d.old_was_unsearched&d.block_trustworthy&d.ice_free,all_units_all_blocks=lambda d:d.unit>=0).items():
    d,u=D[f(D)],U[f(U)]; sd,su=steps(d),steps(u); 
    if nm=='like_the_811': assert (sd['flagged'],sd['measured_long'],sd['pass_long'],sd['survive'])==(811,415,233,195),sd
    uc=np.unique(np.r_[cell(d),cell(u)]); r=np.random.default_rng(3); q={}
    K=dict(flagged=lambda x:np.ones(len(x),bool),pass_any=lambda x:(x.pairtest=='passes').values,pass_long=lambda x:((x.pairtest=='passes')&(x.basis=='72-96 days')).values,survive=lambda x:((x.pairtest=='passes')&(x.basis=='72-96 days')&x.survives).values)
    dr=r.integers(0,len(uc),(2000,len(uc)))
    for k,g in K.items():
        cd=np.array([(g(d)&(cell(d)==c)).sum() for c in uc]); cu=np.array([(g(u)&(cell(u)==c)).sum() for c in uc]); s=cu[dr].sum(1)/np.maximum(cd[dr].sum(1),1); q[k]=dict(up=int(cu.sum()),down=int(cd.sum()),share=round(float(cu.sum()/cd.sum()),4),range=[round(float(x),4) for x in np.percentile(s,[2.5,97.5])],upper_if_zero=round(3.7/cd.sum(),4) if cu.sum()==0 else None)
    if nm=='all_units_all_blocks': q.pop('survive'); sd.pop('survive')
    O[nm]=dict(downhill=sd,uphill=su,share=q)
q=pd.read_pickle(P+'pt/t_quiet.pkl'); q=q[q.vL.notna()&R.block_trustworthy.values[q.unit]]; O['added_later_quiet_ground']=dict(n=len(q),clearly_downslope=int((q.loL>0).sum()),clearly_upslope=int((q.hiL<0).sum()),share_down=round(float((q.loL>0).mean()),3),share_up=round(float((q.hiL<0).mean()),3),median=round(float(q.vL.median()),2))
O['uphill_random_control']=U.pairtest_random_control.value_counts().to_dict()
json.dump(O,open(P+'tt/partA_result.json','w'),indent=1); print(json.dumps(O,indent=1))
