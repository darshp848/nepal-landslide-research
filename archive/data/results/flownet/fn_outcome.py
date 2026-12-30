
"""Step 9b. Who can walk out: near people and all people, for five alarm systems (3 min to react, Tobler walking)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle; from fn_model import *
C,OUT=sys.argv[1:3]; g=Grid(C); wk=np.load(C+"/walk.npz"); tab,LV=wk["tab"],wk["LV"]; L=pd.read_csv(OUT+"/flownet_seismic_sites.csv"); rows=[]
for v,sd in (("A",11),("B",22)):
    s=pickle.load(open(f"{C}/site_{v}.pkl","rb")); cand=s["cand"]; r=np.random.default_rng(sd+1); c,vol,_=sources(g,v,3000,r); ev=simulate(g,c,vol,r); XY=np.column_stack([g.nx,g.ny])*30.; P=np.column_stack([c%g.w,c//g.w])*30.
    for lab,lim,S in (("all people",1e9,s["S"]),("near people (60 min)",60.,s["Sn"])):
        nd=L[(L.valley==v)&(L.people==lab)&(L.range_factor==1)&(L.order<=2)].node.values; res={}
        for rep in range(5):
            q=np.random.default_rng(100+rep); post=tau_stream(ev,cand,q)[:,S[:10]].min(1); d=np.hypot(P[:,None,0]-XY[nd][None,:,0],P[:,None,1]-XY[nd][None,:,1])/1000; sei=np.where((d<=100*np.sqrt(vol/27e6)[:,None])&(q.uniform(0,1,d.shape)<.9),3+d/3.5/60,np.inf).min(1)
            for nm,tau in {"38 min, as in August 2026":np.full(3000,38.),"10 chosen stream posts":post,"2 valley seismic stations":sei,"2 seismic + 10 posts":np.minimum(sei,post),"perfect, 1 min":np.ones(3000)}.items():
                for react in (3.,10.):
                    tot=out=late=0.
                    for e,x in enumerate(ev):
                        if x is None or x["n"].size==0: continue
                        k=(x["h"]>0)&(x["t"]<=lim)
                        if not k.any(): continue
                        n,hh,t=x["n"][k],x["h"][k],x["t"][k]; li=np.minimum(np.searchsorted(LV,hh+2),LV.size-1); hb=np.minimum((hh/5).astype(int),tab.shape[2]-1); p=tab[li,n,hb,-1]; u=t-tau[e]-2; z=np.where(np.isfinite(u),np.floor(u-react),-1); j=np.clip(z,-1,tab.shape[3]-2).astype(int); w=np.where(j>=0,tab[li,n,hb,np.maximum(j,0)],0); tot+=p.sum(); out+=w.sum(); late+=(p-w)[u>0].sum()
                    res.setdefault((nm,react),[]).append((100*out/tot,100*late/tot))
        for (nm,react),q in res.items(): a=np.mean(q,0); rows.append(dict(valley=v,people=lab,alarm=nm,react_min=react,walk_out_pct=round(a[0],1),warned_too_late_pct=round(a[1],1),no_warning_pct=round(100-a.sum(),1)))
T=pd.DataFrame(rows); T.to_csv(OUT+"/flownet_who_gets_out.csv",index=False); print(T.to_string())
