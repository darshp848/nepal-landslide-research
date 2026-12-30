
"""Score every test frame with the frozen detector and the baseline. Reads frozen.json. Usage: test_sites.py site [site ...]"""
import sys,json,pickle,numpy as np,pandas as pd; sys.path.insert(0,'./work/work/scripts'); import fm_lib as fm; from sites import SITES
FZ=json.load(open('./work/work/frozen.json')); DT=FZ['thr']; C=fm.C
def ell(w,la,lo,A):
    """Footprint of area A at a point, 1.5 times longer downslope, plus one pixel."""
    cy=int(np.argmin(abs(w.lat-la))); cx=int(np.argmin(abs(w.lon-lo))); ys,xs,s,_,_=fm.shape_patch(w,cy,cx,A,'block',osf=1); return ys,xs,s>0,cy,cx
def main(sites):
    for n in sites:
        S=SITES[n]; la,lo=S['c']; ws=[]; out=dict(site=n,frames=[],ctrl=[])
        for f in S['f']:
            try: w=fm.Win(n,f,S['T'])
            except Exception as e: print('SKIP',n,f,repr(e)[:100],flush=True); continue
            if len(w.P)<6 or w.el.sum()*w.area<10: print('few pairs',n,f,len(w.P)); continue
            sc=fm.scores(w); ws.append((f,w,sc)); a=w.el.sum()*w.area; ys,xs,m,cy,cx=ell(w,la,lo,S['A']); far=np.hypot((w.lat[:,None]-la)*111.2,(w.lon[None]-lo)*111.32*np.cos(np.radians(la)))>3
            r=dict(site=n,frame=f,pairs=len(w.P),last_pair_end=max(p[9:] for p in w.P),prev_pairs=len(w.dtp),eligible_km2=round(a,1),source_eligible=round(float((w.el[ys,xs]&m).sum()/m.sum()),2),source_visible=round(float((w.vis[ys,xs]&m).sum()/m.sum()),2),sens=round(float(w.sens[cy,cx]),2),slope=round(float(w.slope[ys,xs][m].mean()),0),coh12_source=round(float(w.rho[w.dt<=12][:,ys,xs][:,m].mean()),2) if (w.dt<=12).any() else np.nan,coh12_eligible=round(float(w.rho[w.dt<=12][:,w.el].mean()),2) if (w.dt<=12).any() else np.nan)
            for d,t in DT.items():
                if d not in sc: r['s_'+d]=np.nan; continue
                P=fm.finds(w,sc[d],t,w.el&far); r['finds100_'+d]=round(len(P)/a*100,2); r['s_'+d]=round(float(fm.hit(w,sc[d],[(ys,xs,m)])[0]),2)
            out['frames'].append(r); print({k:v for k,v in r.items() if not k.startswith('finds')},flush=True)
        # matched control slopes, judged by the same any-frame rule at the same places
        rng=np.random.default_rng(7); w0=max(ws,key=lambda x:(x[1].el.sum()))[1]; sl0=out['frames'][0]['slope']; k=0; tries=0
        while k<400 and tries<60000:
            tries+=1; i=rng.integers(22,w0.H-22); j=rng.integers(22,w0.W-22); la1,lo1=w0.lat[i],w0.lon[j]
            if np.hypot((la1-la)*111.2,(lo1-lo)*111.32*np.cos(np.radians(la)))<3: continue
            row=dict(lat=la1,lon=lo1); ok=0; bad=False
            for (f,w,sc),r in zip(ws,out['frames']):
                ys,xs,m,cy,cx=ell(w,la1,lo1,S['A'])
                if cy<22 or cx<22 or cy>w.H-23 or cx>w.W-23: bad=True; break
                if abs(w.slope[ys,xs][m].mean()-r['slope'])>8: bad=True; break
                e=float((w.el[ys,xs]&m).sum()/m.sum()); row['e_'+f]=e; ok+=e>=.25
                for d in DT: row[f'{d}|{f}']=float(fm.hit(w,sc[d],[(ys,xs,m)])[0]) if d in sc else np.nan
            if bad or ok==0: continue
            out['ctrl'].append(row); k+=1
        pickle.dump(out,open(f'{C}/t2_{n}.pkl','wb'))
        maps={f:{d:sc[d].astype('f4') for d in DT if d in sc}|dict(el=w.el,lat=w.lat,lon=w.lon,h=w.h) for f,w,sc in ws}; pickle.dump(maps,open(f'{C}/m2_{n}.pkl','wb')); print(n,'controls',k,flush=True)
if __name__=='__main__': main(sys.argv[1:])
