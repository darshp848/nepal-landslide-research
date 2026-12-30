"""P1: planted recall on five regions not used for tuning, at frozen thresholds and at equal find rates; decoys."""
import sys,json,pickle,numpy as np,pandas as pd; sys.path.insert(0,'scripts'); import fm_lib as fm; from sites import SITES
FZ=json.load(open('frozen.json')); TH=FZ['thr']; C='cache/sim2'; T=dict(achoma='127D_10619_131313',brienz='168D_04258_131313',baige='033D_05902_131313',chamoli='129A_05935_131313',xinmo='128A_05769_131313')
KEY={'F_D6':'F_D6','F_D6b':'F_D6b','F_D2':'F_D2','D6':'D6','D6b':'D6b','D5n':'D5n','D2':'D2','D1':'D1','eBr':'Br','eBt':'Bt'}
R=[];pk={k:[] for k in KEY};A=0;dec=[]
for n,f in T.items():
    b=pickle.load(open(f'{C}/T_{n}.pkl.base','rb'))['base']; w=fm.Win(n,f,SITES[n]['T'],blank=(*SITES[n]['c'],3),prev=False); a=w.el.sum()*w.area; A+=a
    r=pd.DataFrame(pickle.load(open(f'{C}/T_{n}.pkl','rb'))); r['region']=n; R.append(r); d=dict(region=n,eligible_km2=round(a,1),plants=len(r))
    for k,t in KEY.items():
        v=[b[k][i,j] for i,j in fm.finds(w,b[k],-50)] if k in b else []; pk[k]+=v; d['finds100_'+k]=round(sum(x>=TH[t] for x in v)/a*100,2)
    P=fm.finds(w,b['D6'],TH['D6']); v6=np.maximum.reduce([x for x in b['aux']['v6']]) ; d['D6_finds']=len(P); d['D6_uphill']=int(sum(b['aux']['v6'][0][i,j]*np.sign(w.sens[i,j])<0 for i,j in P))
    if 'auxe' in b:
        up=np.maximum.reduce([fm.rz(np.where(np.isfinite(x),-x,0),w.el) for x in b['auxe']['vB']]); d['standard_uphill_finds100']=round(len(fm.finds(w,up,TH['Br']))/a*100,2)
    dec.append(d)
R=pd.concat(R,ignore_index=True); eq={k:float(np.sort(v)[::-1][int(A/100)])+1e-6 for k,v in pk.items()}; print(pd.DataFrame(dec).to_string()); pd.DataFrame(dec).to_csv('table3b_decoys.csv',index=False)
for k,t in KEY.items():
    if k not in R: R[k]=np.nan
    R['f_'+k]=np.where(R[k].isna(),np.nan,R[k]>=TH[t]); R['q_'+k]=np.where(R[k].isna(),np.nan,R[k]>=eq[k]); R['u_'+k]=np.where(R[k].isna(),np.nan,R[k+'_0']>=TH[t])
G=R.groupby(['A','v']); out=G[[p+k for k in ('F_D6','D6','D5n','F_D6b','eBr','eBt') for p in ('f_','q_')]].mean().round(2); out['plants']=G.size(); out['plants_standard']=G['eBr'].count(); out.to_csv('table3_p1_recall.csv'); print(out.to_string()); R.to_pickle(C+'/T_rows.pkl')
def ci(x): x=x.dropna(); n=len(x); p=x.mean(); z=1.96; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return f'{p:.2f} [{c-h:.2f},{c+h:.2f}] n={n}'
for lab,M in (('P1: 1 km2, 1-5 m/yr',R[(R.A==1)&R.v.between(1,5)]),('all 0.25-2 km2, 0.5-10 m/yr',R[(R.A>=.25)&(R.v>=.5)]),('  newly fast',R[(R.A>=.25)&(R.v>=.5)&~R.prev]),('  fast both years',R[(R.A>=.25)&(R.v>=.5)&R.prev]),('slow 0.1 m/yr, >=0.5 km2',R[(R.A>=.5)&(R.v==.1)])):
    print(lab); [print('   ',k,'frozen',ci(M['f_'+k]),'| equal rate',ci(M['q_'+k]),'| same place unplanted',ci(M['u_'+k])) for k in ('F_D6','F_D6b','D6','D5n','eBr','eBt')]
both=R[(R.A>=.25)&(R.v>=.5)&R.eBr.notna()]; print('paired',len(both),'new only',int(((both.q_F_D6==1)&(both.q_eBr==0)).sum()),'standard only',int(((both.q_F_D6==0)&(both.q_eBr==1)).sum()),'both',int(((both.q_F_D6==1)&(both.q_eBr==1)).sum()),'neither',int(((both.q_F_D6==0)&(both.q_eBr==0)).sum()))
json.dump(eq,open(C+'/T_eq.json','w'))
print('\n== threshold set separately in each region to 1 find per 100 km2 (both detectors) =='); rows=[]
for n,f in T.items():
    b=pickle.load(open(f'{C}/T_{n}.pkl.base','rb'))['base']; w=fm.Win(n,f,SITES[n]['T'],blank=(*SITES[n]['c'],3),prev=False); a=w.el.sum()*w.area; m=R.region==n
    for k in KEY:
        v=np.sort([b[k][i,j] for i,j in fm.finds(w,b[k],-50)])[::-1] if k in b else []
        if len(v): t=v[int(a/100)]+1e-6; R.loc[m,'w_'+k]=np.where(R.loc[m,k].isna(),np.nan,R.loc[m,k]>=t)
R.to_pickle(C+'/T_rows.pkl')
for lab,M in (('P1: 1 km2, 1-5 m/yr',R[(R.A==1)&R.v.between(1,5)]),('all 0.25-2 km2, 0.5-10 m/yr',R[(R.A>=.25)&(R.v>=.5)]),('newly fast',R[(R.A>=.25)&(R.v>=.5)&~R.prev]),('fast both years',R[(R.A>=.25)&(R.v>=.5)&R.prev]),('slow 0.1 m/yr, >=0.5 km2',R[(R.A>=.5)&(R.v==.1)])):
    for k in ('F_D6','F_D6b','D6','D5n','D2','D1','eBr','eBt'): rows.append(dict(group=lab,detector=k,frozen=ci(M['f_'+k]),equal_rate_per_region=ci(M['w_'+k]),unplanted=ci(M['u_'+k])))
Q=pd.DataFrame(rows); Q.to_csv('table3c_p1_summary.csv',index=False); print(Q.drop(columns='unplanted').to_string())
both=R[(R.A>=.25)&(R.v>=.5)&R.eBr.notna()]; print('paired',len(both),{(a,b):int(((both.w_F_D6==a)&(both.w_eBr==b)).sum()) for a in (0,1) for b in (0,1)},'(new, standard)')
print(R[(R.A>=.5)].groupby('v')[['w_F_D6','w_F_D6b','w_D6','w_D5n','w_eBr','w_eBt']].mean().round(2).to_string())
