"""POST HOC: slide the end date back through the two years before failure; frozen detector, frozen threshold, same controls."""
import sys,json,os,numpy as np,pandas as pd,datetime as dt; sys.path.insert(0,'scripts'); import fm_lib as fm; from sites import SITES; from test_sites import ell,FZ
rows=[]
for n,f,last in (('elliot','137A_03844_131313','20201126'),('achoma','127D_10619_131313','20200616')):
    d=f'cache/win_al2/{n}_{f}'; allp=json.load(open(f'{d}/sel_{last}.json'))['cur']; S=SITES[n]; ends=sorted({p[9:] for p in allp}); fail=fm.D(S['fail'].replace('-','')); day=dt.timedelta(days=1)
    for T in ends:
        if (fail-fm.D(T)).days>300: continue
        sel=lambda E,mx=60:[p for p in allp if fm.D(p[9:])<=E and (E-fm.D(p[:8])).days<=120 and fm.days(p)<=mx]
        cur=sel(fm.D(T)); prev=sel(fm.D(T)-365*day)
        if len(cur)<15 or sum(fm.days(p)<=24 for p in prev)<4: continue
        t='tl'+T; json.dump(dict(cur=cur,prev=prev),open(f'{d}/sel_{t}.json','w')); w=fm.Win(n,f,t); sc=fm.scores(w,which=['D5n','D5','D6','B']); ys,xs,m,cy,cx=ell(w,*S['c'],S['A']); r=dict(site=n,window_end=T,days_before=(fail-fm.D(T)).days,pairs=len(w.P))
        rng=np.random.default_rng(3); ce=np.argwhere(w.el[22:-22,22:-22])+22; C=[]
        for i,j in ce[rng.permutation(len(ce))[:300]]: y2,x2,m2,_,_=ell(w,w.lat[i],w.lon[j],S['A']); C.append((y2,x2,m2)) if np.hypot(i-cy,j-cx)>30 else None
        a=w.el.sum()*w.area; far=np.ones_like(w.el); far[max(0,cy-30):cy+30,max(0,cx-30):cx+30]=False
        for k in ('F_D6','D6','D5n','Br'):
            if k not in sc: continue
            s=float(fm.hit(w,sc[k],[(ys,xs,m)])[0]); h=fm.hit(w,sc[k],C); r['score_'+k]=round(s/FZ['thr'][k],2) if s>-90 else np.nan; r['ctrl95_'+k]=round(float(np.quantile(h,.95)/FZ['thr'][k]),2); r['rank_'+k]=round(float((h<s).mean()*100),1); r['finds100_'+k]=round(len(fm.finds(w,sc[k],FZ['thr'][k],w.el&far))/a*100,2)
        rows.append(r); print(r,flush=True)
pd.DataFrame(rows).to_csv('table4d_timeline.csv',index=False)
