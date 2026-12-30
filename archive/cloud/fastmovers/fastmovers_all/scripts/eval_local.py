"""POST HOC: same sites, but every detector gets its own threshold in every frame, set to 1 find per 100 km2 away from the source. Uses the saved maps."""
import sys,pickle,numpy as np,pandas as pd; sys.path.insert(0,'scripts'); import fm_lib as fm; from sites import SITES; from eval_sites import pb
import types; rows=[]
for n,S in SITES.items():
    M=pickle.load(open(f'cache/m2_{n}.pkl','rb')); o=pickle.load(open(f'cache/t2_{n}.pkl','rb')); F=pd.DataFrame(o['frames']).set_index('frame'); c=pd.DataFrame(o['ctrl']); la,lo=S['c']; r=dict(site=n,testable=bool(F.source_eligible.max()>=.25))
    for d in ('F_D6','F_D6b','D6','D6b','D2','Br','Bt'):
        hit=False; ch=np.zeros(len(c),bool); best=-9
        for f,m in M.items():
            if d not in m: continue
            w=types.SimpleNamespace(el=m['el'],px=(m['lon'][1]-m['lon'][0])*111320*np.cos(np.radians(la)),py=abs(m['lat'][1]-m['lat'][0])*111200); w.area=w.px*w.py/1e6
            far=np.hypot((m['lat'][:,None]-la)*111.2,(m['lon'][None]-lo)*111.32*np.cos(np.radians(la)))>3; P=fm.finds(w,m[d],-50,m['el']&far); v=np.sort([m[d][i,j] for i,j in P])[::-1]; a=(m['el']&far).sum()*w.area
            t=v[int(a/100)]+1e-6; s=F.loc[f,'s_'+d]; hit|=bool(s>=t); 
            if f'{d}|{f}' in c: ch|=(c[f'{d}|{f}'].values>=t)
        r['found_'+d]=hit; r['chance_'+d]=round(float(ch.mean()),3)
    rows.append(r)
S=pd.DataFrame(rows); S.to_csv('table4e_equal_rate.csv',index=False); print(S.to_string()); T=S[S.testable&(S.site!='blatten')]
for d in ('F_D6','F_D6b','D6','D6b','D2','Br','Bt'): k=int(T['found_'+d].sum()); print(d,f"{k}/{len(T)} chance {T['chance_'+d].sum():.2f} p={pb(T['chance_'+d],k):.4f}",list(S.site[S['found_'+d]]))
