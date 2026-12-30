# Step 6 (after the results were seen; description, no marks): spacing and number of stations. Run from results/.
import pandas as pd,numpy as np,json,os
from scipy.stats import fisher_exact,beta,chi2,spearmanr
def cp(k,n): return (0 if k==0 else 100*beta.ppf(.025,k,n-k+1), 100 if k==n else 100*beta.ppf(.975,k+1,n-k))
def po(k,T): return (0 if k==0 else chi2.ppf(.025,2*k)/2/T, chi2.ppf(.975,2*k+2)/2/T)
c=pd.read_csv('netalarm/netalarm_cases.csv'); D=pd.read_csv('netalarm/netalarm_quiet.csv'); FA=pd.read_csv('netalarm/false_level1.csv'); u=c[c.usable>=3].copy(); u['a']=u.a_caught.astype(bool)
S={}
for g,d in (('main',u[u.main_result]),('new_all_sizes',u[u.set=='new']),('new_no_typhoon',u[(u.set=='new')&~u.case.isin([8,9,52,53])]),('main_no_typhoon',u[u.main_result&~u.case.isin([8,9,52,53])]),('all_10',u[u.volume_Mm3>=10])):
    n=d[d.third_km<=100]; f=d[d.third_km>100]; k1,k2=int(n.a.sum()),int(f.a.sum()); S[g]=dict(near=(k1,len(n),*cp(k1,len(n))),far=(k2,len(f),*cp(k2,len(f))),p=fisher_exact([[k1,len(n)-k1],[k2,len(f)-k2]])[1])
    nn=d[(d.third_km<=100)&(d.usable==8)]; S[g]['near_by_number']={k:(int(nn['n%d'%k].astype(bool).sum()),len(nn)) for k in range(3,9)}
t=u.set_index('case').third_km; D['third']=D.case.map(t); FA['third']=FA.case.map(t); a=FA[FA.all_stations]
for lab,q,w in (('near',D[D.third<=100],a[a.third<=100]),('far',D[D.third>100],a[a.third>100])):
    T=q.live_h.sum()/24/365.25; S['false_'+lab]=dict(networks=int(q.network.nunique()),years=T,raw=(len(w),len(w)/T,*po(len(w),T)),after_check=(int(w.quake_M55.isna().sum()),w.quake_M55.isna().sum()/T,*po(int(w.quake_M55.isna().sum()),T)))
json.dump(S,open('netalarm/spacing.json','w'),indent=1,default=float)
