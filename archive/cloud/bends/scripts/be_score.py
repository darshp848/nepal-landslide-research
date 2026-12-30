"""Step 5: the placement score again with the measured facts. Valley stations and sites as in the placement study (same seeds)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,pickle; sys.path.insert(0,"./work/work_flownet/scripts"); from fn_model import *
FN="./work/work_flownet/cache"; g=Grid(FN); rows=[]; sites=[]; inv=Transformer.from_crs(32645,4326,always_xy=True)
def near(ev,lim): return [None if x is None else (x if x["n"].size==0 else dict(x,pop=np.where(x["t"]<=lim,x["pop"],0.))) for x in ev]
for v,sd in (("A",11),("B",22)):
    name={"A":"Trishuli","B":"Budhi Gandaki"}[v]; s=pickle.load(open(f"{FN}/site_{v}.pkl","rb")); cand=s["cand"]; W={}
    for k,q in (("tr",sd),("te",sd+1)): r=np.random.default_rng(q); c,vol,_=sources(g,v,3000,r); W[k]=(c,vol,simulate(g,c,vol,r))
    XY=np.column_stack([g.nx,g.ny])*30.; x0=g.tr.transform(85.279,27.80); 
    def kkn(c,vol,seed,after,m,hear=None):
        X=g.T.c+(c%g.w+.5)*30; Y=g.T.f-(c//g.w+.5)*30; d=np.hypot(X-x0[0],Y-x0[1])/1000; ok=(d<=100*m*np.sqrt(vol/27e6))&(np.random.default_rng(seed).uniform(0,1,c.size)<.9)
        return np.where(ok,(after+(d-59)/3.5)/60,np.inf)              # 'after' is the measured time for the August slide, 59 km away
    def tau_loc(c,vol,sd_,delay):
        P=np.column_stack([c%g.w,c//g.w])*30.; d=np.hypot(P[:,None,0]-XY[cand][None,:,0],P[:,None,1]-XY[cand][None,:,1])/1000; R=100*np.sqrt(vol/27e6)
        return np.where((d<=R[:,None])&(np.random.default_rng(sd_).uniform(0,1,d.shape)<.9),delay+d/3.5/60,np.inf).astype(np.float32)
    for lab,lim in (("all people",1e9),("reached within 60 min",60.)):
        Btr,Bte=benefit(near(W["tr"][2],lim)),benefit(near(W["te"][2],lim)); pf=Bte[:,4].mean(); add=lambda o,x: rows.append(dict(valley=name,people=lab,option=o,pct_of_perfect=round(100*float(x)/pf,1)))
        for m in (1,2):
            a3=np.mean([look(Bte,kkn(*W["te"][:2],i,180.,m)[:,None]).mean() for i in range(5)]); a1=np.mean([look(Bte,kkn(*W["te"][:2],i,52.,m)[:,None]).mean() for i in range(5)]); am=np.mean([look(Bte,kkn(*W["te"][:2],i,200.,m)[:,None]).mean() for i in range(5)])
            add(f"KKN alone, old assumption (3 min), range x{m}",a3); add(f"KKN alone, measured (32 s + 20 s feed), warn both valleys, range x{m}",a1)
            add(f"KKN alone, wait for matching (180 s + 20 s), right valley 78 % (with EVN), range x{m}",.783*am); add(f"KKN alone, wait for matching (180 s + 20 s), right valley 69 % (KKN with east, SHL: the set since October), range x{m}",.687*am)
        for dl in (3.,1.):
            a=look(Btr,tau_loc(*W["tr"][:2],5,dl)); b=look(Bte,tau_loc(*W["te"][:2],6,dl)); S,_=greedy(a,3); kt=look(Btr,kkn(*W["tr"][:2],1,52.,1)[:,None])[:,0]; ke=look(Bte,kkn(*W["te"][:2],2,52.,1)[:,None])[:,0]; SK,_=greedy(a,3,base=kt)
            for k in (1,2): add(f"{k} valley station(s), {dl:.0f}-min alarm",value(b,S[:k]).mean()); add(f"{k} valley station(s), {dl:.0f}-min alarm, plus KKN measured, sites chosen with KKN",value(b,SK[:k],ke).mean()); add(f"{k} valley station(s), {dl:.0f}-min alarm, plus KKN measured, old sites kept",value(b,S[:k],ke).mean())
            for o,Q_ in (("without KKN",S),("with KKN",SK)):
                for j,i in enumerate(Q_[:2],1): n=cand[i]; X,Y=g.T*(g.nx[n]+.5,g.ny[n]+.5); lo,la=inv.transform(X,Y); sites.append(dict(valley=name,people=lab,alarm_min=dl,chosen=o,order=j,lat=round(la,2),lon=round(lo,2)))
T=pd.DataFrame(rows); T.to_csv("./work/results/bends/bends_score.csv",index=False); print(T.pivot_table(index=["people","option"],columns="valley",values="pct_of_perfect",sort=False).to_string()); Q=pd.DataFrame(sites); Q.to_csv("./work/results/bends/bends_sites.csv",index=False); print(Q.to_string())
z=np.load("./work/work_bends/cache/zone.npz")["zone"]; fa=365.25/13; both=np.maximum(*z).sum(); print("false alarms a year",round(fa,1),"; people in both zones",round(both),"; warned people-times a year if every one is passed on (million)",round(fa*both/1e6,2),"; false alarms per large collapse if all 0.4/yr of the Himalaya fell here",round(fa/.4)); print("DONE")
