"""POST HOC, after the test: (a) sources scored on all visible ground, (b) coherence hole without the year-earlier term, (c) hole depth in both years."""
import sys,json,pickle,numpy as np,pandas as pd; sys.path.insert(0,'scripts'); import fm_lib as fm; from sites import SITES; from test_sites import ell,FZ
rows=[]
for n,S in SITES.items():
    for f in S['f']:
        w=fm.Win(n,f,S['T']); 
        if len(w.P)<10 or w.el.sum()*w.area<10: continue
        ys,xs,m,cy,cx=ell(w,*S['c'],S['A']); allg=w.vis&((w.rho[w.dt<=24]>0).sum(0)>=8)&(w.wc[...,2]<.1); allg[:8]=allg[-8:]=False; allg[:,:8]=allg[:,-8:]=False
        sc=fm.scores(w,which=['D5s','D5n','D6','D6b','D5']); a=(w.dt<=12); r=dict(site=n,frame=f[:4]); rr=lambda R,d,k: float(np.log((fm.F2(R[d<=24].mean(0),k[0])[cy,cx]/k[0].sum()+.02)/(fm.F2(R[d<=24].mean(0),k[1])[cy,cx]/k[1].sum()+.02)))
        k=(fm.disc(300,w.px,w.py),fm.disc(900,w.px,w.py,500)); r['coh_ratio_now']=round(np.exp(rr(w.rho,w.dt,k)),2); r['coh_ratio_year_before']=round(np.exp(rr(w.rhop,w.dtp,k)),2) if w.rhop is not None and (w.dtp<=24).any() else np.nan
        far=np.ones_like(w.el); far[max(cy-30,0):cy+30,max(cx-30,0):cx+30]=False; rng=np.random.default_rng(5)
        for lab,el in (('strict',w.el),('all',allg)):
            ce=np.argwhere(el&far); ce=ce[(ce[:,0]>22)&(ce[:,1]>22)&(ce[:,0]<w.H-23)&(ce[:,1]<w.W-23)]; C=[]
            for i,j in ce[rng.permutation(len(ce))[:300]]: y2,x2,m2,_,_=ell(w,w.lat[i],w.lon[j],S['A']); C.append((y2,x2,m2))
            for d in ('D5s','D5n','F_D6','D6b'):
                if d in sc: s=float(fm.hit(w,sc[d],[(ys,xs,m)],el)[0]); h=fm.hit(w,sc[d],C,el); r[f'{lab}_{d}']=round(s/FZ['thr'][d],2) if d in FZ['thr'] and s>-90 else (round(s,2) if s>-90 else np.nan); r[f'{lab}_rank_{d}']=round(float((h<s).mean()*100),1) if s>-90 else np.nan
        rows.append(r); print(r,flush=True)
pd.DataFrame(rows).to_csv('table4c_posthoc.csv',index=False)
