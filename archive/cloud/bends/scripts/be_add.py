"""Extra, not in the task's fail branch: EVN is not live, so how many added stations bring the live set (KKN up+north, SHL) back over the marks?
200 made-up slides choose, 200 others test. Added stations: three components with KKN's real noise from other hours."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; import pandas as pd
g=Grid(FN); Z=pickle.load(open(C+"/lib.pkl","rb")); rng=np.random.default_rng(606); val=Z["valley"]; two=val<2; v2=val[two]; nr=int(two.sum())
extra={f"P{i:02d}":(lo,la) for i,(la,lo) in enumerate((la,lo) for la in (27.95,28.15,28.35,28.55) for lo in (84.60,84.95,85.30,85.65))}
Q=Quake(extra); nm=["KKN","SHL"]+list(extra); t=time.time()
S,_,_=library(g,Z["cells"][two],Q,nm); print("library",S.shape,round(time.time()-t),flush=True); A,B,O=start_cells(g); Ns=Noise(("KKN","SHL"))
def world(n): E=slides(g,np.concatenate([rng.choice(A,n),rng.choice(B,n)]),rng); G,_=make(g,E,Q,nm); return (*noisy(G,Ns,rng,nm),E["off"],np.repeat([0,1],n))
tr,te=world(100),world(100); print("slides",round(time.time()-t),flush=True)
def share(w,names):
    c=[0,1]+[3*nm.index(x)+k for x in names if x!="KKN" for k in range(3)]; M,_=judge(w[0],w[1],w[2],S,c,nr); return (v2[M.argmin(1)]==w[3][:,None]).mean(0)
rows=[]; cur=["SHL"]; r=share(te,cur); rows.append(dict(added=0,place="",lat=np.nan,lon=np.nan,**{f"right_pct_{T}s":100*x for T,x in zip(TIMES,r)})); print(rows[-1],flush=True)
for k in (1,2,3):
    best=max(((share(tr,cur+[x])[3],x) for x in extra if x not in cur)); cur.append(best[1]); r=share(te,cur); rows.append(dict(added=k,place=best[1],lat=extra[best[1]][1],lon=extra[best[1]][0],**{f"right_pct_{T}s":100*x for T,x in zip(TIMES,r)})); print(rows[-1],"train",best[0],round(time.time()-t),flush=True); pd.DataFrame(rows).round(2).to_csv("./work/results/bends/bends_added_stations.csv",index=False)
rq=np.random.default_rng(3); q=[]
for _ in range(5): q.append(share(te,["SHL"]+list(rq.choice(list(extra),2,replace=False)))[3])
print("two added at random places, 180 s:",np.round(q,3)); rows.append(dict(added=2,place="random pairs, mean of 5",lat=np.nan,lon=np.nan,right_pct_180s=100*np.mean(q))); pd.DataFrame(rows).round(2).to_csv("./work/results/bends/bends_added_stations.csv",index=False); print("DONE")
