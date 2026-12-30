"""Tables 4 and 5: real sites, matched slopes, chance level, find rates."""
import sys,json,pickle,glob,os,numpy as np,pandas as pd; sys.path.insert(0,'scripts'); from sites import SITES
FZ=json.load(open('frozen.json')); TH=FZ['thr']; DET=list(TH); rows=[]; fr=[]
def pb(ps,k):
    d=np.array([1.]); 
    for p in ps: d=np.convolve(d,[1-p,p])
    return float(d[k:].sum())
for n in SITES:
    f=f'cache/t2_{n}.pkl'
    if not os.path.exists(f): continue
    o=pickle.load(open(f,'rb')); F=pd.DataFrame(o['frames']); fr.append(F); c=pd.DataFrame(o['ctrl']); r=dict(site=n,failed=SITES[n]['fail'] or 'not failed',area_km2=SITES[n]['A'],frames=len(F),best_eligible=F.source_eligible.max(),testable=bool(F.source_eligible.max()>=.25),controls=len(c))
    for d in DET:
        s=F['s_'+d].max(); m=c[[x for x in c if x.startswith(d+'|')]].max(axis=1); r['found_'+d]=bool(s>=TH[d]); r['chance_'+d]=round(float((m>=TH[d]).mean()),3); r['score_'+d]=round(float(s/TH[d]),2); r['rank_'+d]=round(float((m<s).mean()*100),1)
    rows.append(r)
S=pd.DataFrame(rows); F=pd.concat(fr); S.to_csv('table4_sites.csv',index=False); F.to_csv('table4b_site_frames.csv',index=False)
pd.set_option('display.width',250); print(S[['site','testable','best_eligible','controls']+[f'{a}_{d}' for d in (FZ['chosen'],'Br') for a in ('found','chance','score','rank')]].to_string())
for lab,T in (('testable, all',S[S.testable&(S.site!='blatten')]),('testable failures',S[S.testable&(S.failed!='not failed')&(S.site!='blatten')])):
    print(lab,len(T))
    for d in DET: k=int(T['found_'+d].sum()); print(f"  {d:6s} found {k}/{len(T)} expected by chance {T['chance_'+d].sum():.2f} p={pb(T['chance_'+d],k):.4f}  {list(T.site[T['found_'+d]])}")
print('finds per 100 km2, median over frames'); print(F[[x for x in F if x.startswith('finds')]].median().to_string()); print(F[['site','frame','eligible_km2','source_eligible','coh12_source','coh12_eligible']+['finds100_'+FZ['chosen'],'finds100_Br','s_'+FZ['chosen'],'s_D6','s_D5n','s_Br']].to_string())
