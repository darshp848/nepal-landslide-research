"""Extra: valley stations and arrival order. The valley whose own station hears the slide first is warned; if only one hears it, that one; if none, both when KKN hears it."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; from fn_model import simulate; import pandas as pd
g=Grid(FN); Z=pickle.load(open(C+"/lib.pkl","rb")); E=Z["E"]["main"]; true=np.repeat([0,1],NE); zone=np.load(C+"/zone.npz")["zone"]; rng=np.random.default_rng(8)
F=np.zeros((600,g.nn),np.float32)
for i,x in enumerate(simulate(g,E["cell"],E["V"],np.random.default_rng(12))):
    if x is not None and x["n"].size: np.maximum.at(F[i],x["n"],x["pop"])
P_=np.column_stack([g.T.c+(E["cell"]%g.w+.5)*30,g.T.f-(E["cell"]//g.w+.5)*30])/1000; rows=[]
SA=[(85.47,28.38),(85.30,28.54)]; SB=[(84.84,28.52),(84.72,28.71)]          # sites from the placement study, all people
def run(n,rf,p=.9,reps=20):
    X=np.array([g.tr.transform(*q) for q in SA[:n]+SB[:n]+[(85.279,27.80)]])/1000; v=np.array([0]*n+[1]*n+[2]); d=np.hypot(*(P_[:,None]-X[None]).transpose(2,0,1)); o=[]
    for _ in range(reps):
        h=(d<=100*rf*np.sqrt(E["V"]/27e6)[:,None])&(rng.uniform(0,1,d.shape)<p); t=np.where(h,d/(5.8*rng.normal(1,.03,(600,1)))+rng.normal(0,1.5,d.shape)+rng.exponential(2,d.shape),np.inf)
        a=t[:,v==0].min(1); b=t[:,v==1].min(1); W=np.column_stack([a<b,b<a]); none=~np.isfinite(np.minimum(a,b)); W[none]=(h[:,-1]&none)[none][:,None]
        z=np.maximum(np.where(W[:,:1],zone[0],0),np.where(W[:,1:],zone[1],0)); o.append((W[np.arange(600),true].mean(),W.all(1).mean(),(~W.any(1)).mean(),np.maximum(z-F,0).sum(1).mean(),np.where(z>0,0,F).sum()/F.sum()))
    m=100*np.mean(o,0); return dict(stations_per_valley=n,range_factor=rf,works_pct=100*p,right_valley_warned_pct=m[0],both_warned_pct=m[1],nobody_warned_pct=m[2],warned_needlessly_per_slide=m[3]/100,missed_pct_of_flooded=m[4])
for n in (1,2):
    for rf in (.5,1): rows.append(run(n,rf))
T=pd.DataFrame(rows).round(1); T.to_csv("./work/results/bends/bends_first_station.csv",index=False); print(T.to_string()); print("DONE")
