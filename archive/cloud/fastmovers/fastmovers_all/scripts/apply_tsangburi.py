"""Frozen detector on Tsangbu Ri, July-November of each year. Run once, after everything else."""
import sys,json,os,pickle,numpy as np,pandas as pd; sys.path.insert(0,'scripts'); import fm_lib as fm; from test_sites import ell,FZ
TH=FZ['thr']; la,lo,A=28.288,85.527,.74; rows=[]
for f in ('121D_06267_131313','019D_06217_131313'):
    d=f'cache/win_al2/devL_{f}'
    for y in range(2016,2024):
        T=f'{y}1115'; p=f'{d}/sel_{T}.json'
        if not os.path.exists(p): continue
        j=json.load(open(p)); q=f'{d}/sel_{y-1}1115.json'
        if not j['prev'] and os.path.exists(q): j['prev']=json.load(open(q))['cur']; json.dump(j,open(p+'.t','w')); os.replace(p+'.t',p)
        if len(j['cur'])<8: print(f,y,'too few pairs',len(j['cur'])); continue
        w=fm.Win('devL',f,T); sc=fm.scores(w); ys,xs,m,cy,cx=ell(w,la,lo,A); a=w.el.sum()*w.area; r=dict(frame=f[:4],year=y,pairs=len(w.P),prev_pairs=len(w.dtp),eligible=round(float((w.el[ys,xs]&m).sum()/m.sum()),2))
        rng=np.random.default_rng(3); ce=np.argwhere(w.el[22:-22,22:-22])+22; C=[]
        for i,j_ in ce[rng.permutation(len(ce))[:1500]]:
            y2,x2,m2,_,_=ell(w,w.lat[i],w.lon[j_],A)
            if np.hypot((w.lat[i]-la)*111.2,(w.lon[j_]-lo)*98)>3 and abs(w.slope[y2,x2][m2].mean()-w.slope[ys,xs][m].mean())<8 and (w.el[y2,x2]&m2).sum()/m2.sum()>=.25: C.append((y2,x2,m2))
            if len(C)>=300: break
        for k in (FZ['chosen'],'D6','D5n','Br'):
            if k not in sc: continue
            s=float(fm.hit(w,sc[k],[(ys,xs,m)])[0]); h=fm.hit(w,sc[k],C); r['score_'+k]=round(s/TH[k],2) if s>-90 else np.nan; r['rank_'+k]=round(float((h<s).mean()*100),1); r['ctrl_flagged_'+k]=round(float((h>=TH[k]).mean()),3)
        r['controls']=len(C); rows.append(r); print(r,flush=True)
pd.DataFrame(rows).to_csv('table5_tsangburi.csv',index=False)
