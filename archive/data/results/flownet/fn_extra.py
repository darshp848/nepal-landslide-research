
"""Step 8. Added flood-height variants of T4; table by place (arrival, walking, warning); hydropower and roads in the flood."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle, pyarrow.parquet as pq, shapely; from fn_model import *; from scipy.spatial import cKDTree
C,D,OUT=sys.argv[1:4]; g=Grid(C); wk=np.load(C+"/walk.npz"); tab,LV,W30=wk["tab"],wk["LV"],wk["W30"]; XY=np.column_stack([g.nx,g.ny])*30.; rows=[]; pl=[]; hp=[]
def world(v,n,sd,**k): r=np.random.default_rng(sd); c,vol,_=sources(g,v,n,r); return simulate(g,c,vol,r,**k)
def near(ev,lim): return [None if x is None else (x if x["n"].size==0 else dict(x,pop=np.where(x["t"]<=lim,x["pop"],0.))) for x in ev]
def M_(ev,cand,sd,reps=3):
    B=benefit(ev); r=np.random.default_rng(sd); t=tau_stream(ev,cand,r,pdet=1.1); return np.concatenate([look(B,np.where(r.uniform(0,1,t.shape)<.95,t,np.inf).astype(np.float32)) for _ in range(reps)]),B[:,int(1/TSTEP)].mean()
PL={"A":{"Rasuwagadhi (border)":(85.3785,28.2772),"Timure":(85.372,28.262),"Syabrubesi":(85.345,28.162),"Betrawati":(85.185,27.972),"Trishuli Bazar / Bidur":(85.149,27.922),"Devighat":(85.118,27.862),"Galchhi":(85.003,27.796),"Malekhu":(84.835,27.81),"Mugling":(84.561,27.855)},
    "B":{"Samagaun":(84.640,28.590),"Namrung":(84.700,28.565),"Philim / Salleri":(84.886,28.362),"Jagat":(84.896,28.351),"Machha Khola":(84.873,28.230),"Soti Khola":(84.860,28.152),"Arughat":(84.811,28.047),"Benighat":(84.785,27.810)}}
infra=pq.read_table(D+"/ov_infrastructure.parquet").to_pandas(); infra=infra[infra["class"].isin(["dam","plant","weir"])]
for v,sd in (("A",11),("B",22)):
    s=pickle.load(open(f"{C}/site_{v}.pkl","rb")); cand=s["cand"]; RU=s["RU"]
    rs=lambda n,k:(RU[n][k] if isinstance(RU[n],dict) else RU[n][:k])
    for lab,kw in (("as designed",{}),("flood rise at least 3 m",dict(rise=3.)),("half the flood rise",dict(hfac=.5)),("a quarter of the flood rise",dict(hfac=.25))):
        a=world(v,3000,sd,**kw); b=world(v,3000,sd+1,**kw); ex=np.mean([x["pop"].sum() if x is not None else 0 for x in b])
        for nm,lim in (("all",1e9),("near (60 min)",60.)):
            m,_=M_(near(a,lim),cand,1); q,pf=M_(near(b,lim),cand,2); S,_=greedy(m,10)
            for k in (5,10):
                rr={n:q[:,rs(n,k)].max(1).mean() for n in RU}; bn=max(rr,key=rr.get); w=q[:,S[:k]].max(1).mean(); rows.append(dict(valley=v,flood=lab,people=nm,sensors=k,people_in_flood_per_collapse=ex,chosen_pct_of_perfect=100*w/pf,best_rule=bn,gain_over_best_rule_pct=100*(w/rr[bn]-1)))
        if lab=="as designed": te=b
    r=np.random.default_rng(77); t10=tau_stream(te,cand,r); al={"perfect":np.ones(3000),"10 posts (near)":t10[:,s["Sn"][:10]].min(1),"seismic + 10 posts":np.minimum(tau_seismic(g,s["te_c"],s["te_v"],np.random.default_rng(1))[0],t10[:,s["Sns"][:10]].min(1))}
    kt=cKDTree(XY[cand])
    for nm,(lo,la) in PL[v].items():
        i=g.cell(lo,la); j=cand[kt.query_ball_point([(i%g.w)*30.,(i//g.w)*30.],1200)]; j=j[g.acc[g.rep[j]]*9e-4>150]; st=set(j.tolist()); m=np.isin(g.cn,j)&(g.hand<30)&(g.pop.ravel()>0); wt=W30[m]; pw=g.pop.ravel()[m]; ok=np.isfinite(wt); o=np.argsort(np.where(ok,wt,999)); cw=np.cumsum(pw[o])
        T=[]; tot=0; esc={k:0. for k in al}; mins={k:[] for k in al}
        for e,x in enumerate(te):
            if x is None or x["n"].size==0: continue
            k=np.isin(x["n"],j)&(x["h"]>0)
            if not k.any(): continue
            T.append(x["t"][k].min()); n,hh,t=x["n"][k],x["h"][k],x["t"][k]; li=np.minimum(np.searchsorted(LV,hh+2),LV.size-1); hb=np.minimum((hh/5).astype(int),tab.shape[2]-1); p=tab[li,n,hb,-1]; tot+=p.sum()
            for kk,a_ in al.items():
                u=t-a_[e]-2; mins[kk].append(max(T[-1]-a_[e]-2,0) if np.isfinite(a_[e]) else 0); q=np.where(np.isfinite(u),np.floor(u-3),-1); z=np.clip(q,-1,tab.shape[3]-2).astype(int); esc[kk]+=np.where(z>=0,tab[li,n,hb,np.maximum(z,0)],0).sum()
        T=np.array(T); d=dict(valley=v,place=nm,people_below_30m=round(pw.sum()),collapses_reaching_pct=100*len(T)/3000,arrival_5=np.percentile(T,5) if len(T) else np.nan,arrival_median=np.median(T) if len(T) else np.nan,arrival_95=np.percentile(T,95) if len(T) else np.nan,walk_median_min=np.where(ok,wt,999)[o][min(np.searchsorted(cw,.5*cw[-1]),len(o)-1)] if len(o) else np.nan,walk_p90_min=np.where(ok,wt,999)[o][min(np.searchsorted(cw,.9*cw[-1]),len(o)-1)] if len(o) else np.nan)
        for kk in al: d["median useful min, "+kk]=np.median(mins[kk]) if mins[kk] else np.nan; d["can walk out %, "+kk]=100*esc[kk]/tot if tot>0 else np.nan
        pl.append(d)
    # hydropower: dams and plants close to a modelled river
    hit={}
    for e,x in enumerate(te):
        if x is None or x["n"].size==0: continue
        for n,t,h in zip(x["n"],x["t"],x["h"]):
            if h>0: hit.setdefault(int(n),[]).append((t,h,al["10 posts (near)"][e]))
    kn=cKDTree(XY[cand]); 
    for a,b,cl in zip(infra.names,infra.geometry,infra["class"]):
        c=shapely.from_wkb(b).centroid; i=g.cell(c.x,c.y)
        if not(0<=i<g.h*g.w): continue
        n=int(g.cn[i]); 
        if n<0 or n not in hit or g.hand[i]>30 or g.acc[g.rep[n]]*9e-4<100: continue
        q=np.array(hit[n]); q=q[q[:,1]>=g.hand[i]]
        if len(q)<10: continue
        hp.append(dict(valley=v,kind=cl,name=(a or {}).get("primary") if a else None,lat=round(c.y,2),lon=round(c.x,2),height_above_river_m=round(float(g.hand[i])),collapses_reaching_pct=round(100*len(q)/3000,1),arrival_median_min=round(float(np.median(q[:,0])),1),useful_min_median_10_posts=round(float(np.median(np.clip(q[:,0]-q[:,2]-2,0,None))),1)))
    print(v,"done",flush=True)
pd.DataFrame(rows).round(1).to_csv(OUT+"/flownet_flood_height_variants.csv",index=False); print(pd.DataFrame(rows).round(1).to_string())
pl=pd.DataFrame(pl).round(1); pl.to_csv(OUT+"/flownet_places.csv",index=False); print(pl.T.to_string())
hp=pd.DataFrame(hp).drop_duplicates(["valley","lat","lon"]); hp.to_csv(OUT+"/flownet_hydropower.csv",index=False); print(hp.sort_values(["valley","arrival_median_min"]).to_string())
