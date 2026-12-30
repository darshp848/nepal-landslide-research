
"""Step 9. Added: longer seismic range, and seismic stations placed inside the valley, compared with stream posts."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle; from fn_model import *
C,OUT=sys.argv[1:3]; g=Grid(C); rows=[]; loc=[]; inv=Transformer.from_crs(32645,4326,always_xy=True)
def near(ev,lim): return [None if x is None else (x if x["n"].size==0 else dict(x,pop=np.where(x["t"]<=lim,x["pop"],0.))) for x in ev]
for v,sd in (("A",11),("B",22)):
    s=pickle.load(open(f"{C}/site_{v}.pkl","rb")); cand=s["cand"]; W={}
    for k,q in (("tr",sd),("te",sd+1)): r=np.random.default_rng(q); c,vol,_=sources(g,v,3000,r); W[k]=(c,vol,simulate(g,c,vol,r))
    XY=np.column_stack([g.nx,g.ny])*30.
    def tau_loc(c,vol,sd,delay=3.,r27=100.,p=.9):
        P=np.column_stack([c%g.w,c//g.w])*30.; d=np.hypot(P[:,None,0]-XY[cand][None,:,0],P[:,None,1]-XY[cand][None,:,1])/1000; R=r27*np.sqrt(vol/27e6)
        return np.where((d<=R[:,None])&(np.random.default_rng(sd).uniform(0,1,d.shape)<p),delay+d/3.5/60,np.inf).astype(np.float32)
    for lab,lim in (("all people",1e9),("near people (60 min)",60.)):
        Btr,Bte=benefit(near(W["tr"][2],lim)),benefit(near(W["te"][2],lim)); pf=Bte[:,4].mean()
        for m in (1,2,4):
            q=np.mean([look(Bte,tau_seismic(g,W["te"][0],W["te"][1],np.random.default_rng(i),r27=100.*m)[0][:,None]).mean() for i in range(5)]); rows.append(dict(valley=v,people=lab,option=f"existing distant stations, range x{m}",sensors=3,pct_of_perfect=100*q/pf))
        for m in (.5,1,2):
            a=look(Btr,tau_loc(*W["tr"][:2],5,r27=100.*m)); b=look(Bte,tau_loc(*W["te"][:2],6,r27=100.*m)); S,_=greedy(a,5)
            if m<=1:
                ok=g.NP.ravel()[g.rep[cand]]>0; SN,_=greedy(a,3,allow=ok); rq=np.random.default_rng(4)
                for k in (1,2,3): rows.append(dict(valley=v,people=lab,option=f"seismic stations, Nepal side only, range x{m}",sensors=k,pct_of_perfect=100*value(b,SN[:k]).mean()/pf))
                big=np.flatnonzero(g.acc[g.rep[cand]]*9e-4>100)
                for k in (1,2,3): rows.append(dict(valley=v,people=lab,option=f"seismic stations at random river sites (median of 200), range x{m}",sensors=k,pct_of_perfect=100*np.median([value(b,rq.choice(big,k,replace=False)).mean() for _ in range(200)])/pf))
            for o_,j in enumerate(S[:3],1):
                n=cand[j]; X,Y=g.T*(g.nx[n]+.5,g.ny[n]+.5); lo,la=inv.transform(X,Y); loc.append(dict(valley=v,people=lab,range_factor=m,order=o_,lat=round(la,2),lon=round(lo,2),node=int(n),country="Nepal" if g.NP.ravel()[g.rep[n]] else "China"))
            for k in (1,2,3,5): rows.append(dict(valley=v,people=lab,option=f"seismic stations in the valley, 3 min, range x{m}",sensors=k,pct_of_perfect=100*value(b,S[:k]).mean()/pf))
        p=tau_stream(W["te"][2],cand,np.random.default_rng(8)); M=look(Bte,p); SS=s["S"] if lim>1e8 else s["Sn"]
        for k in (1,2,3,5,10): rows.append(dict(valley=v,people=lab,option="stream posts, chosen",sensors=k,pct_of_perfect=100*value(M,SS[:k]).mean()/pf))
T=pd.DataFrame(rows); T["pct_of_perfect"]=T.pct_of_perfect.round(1); T.to_csv(OUT+"/flownet_seismic_options.csv",index=False); print(T.pivot_table(index=["people","option","sensors"],columns="valley",values="pct_of_perfect").to_string())

pd.DataFrame(loc).to_csv(OUT+"/flownet_seismic_sites.csv",index=False); print(pd.DataFrame(loc).to_string())
