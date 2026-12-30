"""truthtest part A, additions (added later): exact count ranges, and what unflagged quiet ground does in the same long-pair test."""
import sys,json; sys.path.insert(0,'./work/fc/pt'); import numpy as np,pandas as pd,pt_analyse as A; from pt_analyse import R,P; from scipy.stats import chi2
O=json.load(open(P+'tt/partA_result.json')); ex=lambda k:[0. if k==0 else chi2.ppf(.025,2*k)/2,chi2.ppf(.975,2*k+2)/2]
for nm in ('like_the_811','like_the_811_ice_free'):
    for s,v in O[nm]['share'].items(): v['exact_count_range']=[round(x/v['down'],4) for x in ex(v['up'])]
U=pd.read_pickle(P+'pt/units.pkl'); S=pd.read_csv(P+'deliver3/states.csv',low_memory=False); in8=S.in_811.values
q=pd.read_pickle(P+'pt/t_quiet.pkl'); LA=set(U.unit[(U.basis=='72-96 days')&in8[U.unit]]); q=q[q.vL.notna()&q.unit.isin(LA)].reset_index(drop=True)
src=q.quiet.values; cell=(np.floor(R.lon.values[src]/.1)*1000+np.floor(R.lat.values[src]/.1)).astype(int); uc=np.unique(cell); w=[np.flatnonzero(cell==c) for c in uc]; r=np.random.default_rng(3); d=(q.loL>0).values; u=(q.hiL<0).values; B=[]
for _ in range(2000): i=np.concatenate([w[j] for j in r.integers(0,len(uc),len(uc))]); B.append((d[i].mean(),u[i].mean(),q.vL.values[i].mean() if 0 else np.median(q.vL.values[i])))
c=np.percentile(B,[2.5,97.5],axis=0); O['added_later_quiet_ground']=dict(what='quiet patches matched to the 415 units, 72-96 day pairs',n=len(q),clearly_downslope=int(d.sum()),clearly_upslope=int(u.sum()),share_down=[round(float(x),3) for x in (d.mean(),*c[:,0])],share_up=[round(float(x),3) for x in (u.mean(),*c[:,1])],median_cm_per_yr=[round(float(x),2) for x in (q.vL.median(),*c[:,2])],if_all_415_were_quiet_passes=round(415*float(d.mean()),1),as_share_of_233=[round(415*float(x)/233,3) for x in (d.mean(),*c[:,0])])
# the whole pass rule: lower bound above zero AND upper bound not under 0.7 of the expected speed (the expected speed of the flagged unit the patch is matched to)
e=U.set_index('unit').expected.reindex(q.unit).values; assert np.isfinite(e).all(); p=d&~(q.hiL.values<.7*e); Bp=np.percentile([p[np.concatenate([w[j] for j in r.integers(0,len(uc),len(uc))])].mean() for _ in range(2000)],[2.5,97.5]); Q=O['added_later_quiet_ground']; Q.pop('if_all_415_were_quiet_passes'); Q.pop('as_share_of_233')
Q.update(would_pass_whole_rule=int(p.sum()),share_pass=[round(float(x),3) for x in (p.mean(),*Bp)],would_fail=int((q.hiL.values<.7*e).sum()),if_all_415_were_quiet_passes=round(415*float(p.mean()),1),as_share_of_233=[round(415*float(x)/233,3) for x in (p.mean(),*Bp)])
json.dump(O,open(P+'tt/partA_result.json','w'),indent=1); print(json.dumps(O['added_later_quiet_ground'])); print({s:v for s,v in O['like_the_811']['share'].items()}); print({s:v for s,v in O['like_the_811_ice_free']['share'].items()})
