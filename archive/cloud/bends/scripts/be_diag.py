"""Added after step 3: how far to trust the answers. Side valley, distance, size, margin, and how much of the real shaking is explained."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; import pandas as pd
OUT="./work/results/bends"; Z=pickle.load(open(C+"/lib.pkl","rb")); P=pickle.load(open(C+"/paper.pkl","rb")); R2=pickle.load(open(C+"/repeat.pkl","rb")); X=pickle.load(open(C+"/events.pkl","rb")); val=Z["valley"]; v2=val[val<2]; true=P["true"]; E=Z["E"]["main"]; rows=[]
def add(n,M,tr,v=v2): 
    ok=v[M.argmin(1)]==tr[:,None]
    for q,T in enumerate(TIMES): k=int(ok[:,q].sum()); a,b=wilson(k,len(ok)); rows.append(dict(test=n,seconds=int(T),slides=len(ok),right_valley_pct=round(100*k/len(ok),1),low95=round(100*a,1),high95=round(100*b,1)))
for n,m in P["R"].items():
    m=m[0] if isinstance(m,tuple) else m
    if n=="three-way": add("three-way: also slides from neighbouring basins",m,np.concatenate([true,np.full(NE,2)]),val)
    else: add({"K2":"check K2: noise only","two-stage":"two-stage slides"}.get(n,n),m,true)
for n,m in R2["R"].items(): add("second set: "+n,m[0],R2["true"])
pd.DataFrame(rows).to_csv(OUT+"/bends_right_valley.csv",index=False)
M=P["R"]["main: KKN up+north, EVN, SHL"][0]; top=M.argmin(1); q=3; ok=v2[top[:,q]]==true; ll=Z["ll"][:2*NL]; d=np.hypot((ll[top[:,q],0]-P["info"][:,0])*98.0,(ll[top[:,q],1]-P["info"][:,1])*111.2); near=np.array([np.hypot((ll[:,0]-a)*98,(ll[:,1]-b)*111.2).min() for a,b in P["info"][:,:2]])
print("180 s: right side valley",(Z["side"][:2*NL][top[:,q]]==Z["eside"]["main"]).mean().round(3),"; side valleys in library",len(set(Z["side"][:2*NL])),"; true side valley is in library",np.isin(Z["eside"]["main"],Z["side"][:2*NL]).mean().round(3)); print("distance of answer km 10/50/90%",np.percentile(d,[10,50,90]).round(1),"nearest library route km median",np.median(near).round(1))
b=[]
for a,z in ((5e6,1.5e7),(1.5e7,5e7),(5e7,2e8)): m=(E["V"]>=a)&(E["V"]<z); b.append(dict(group=f"{a/1e6:.0f}-{z/1e6:.0f} million m3",slides=int(m.sum()),right_valley_pct_180s=round(100*ok[m].mean(),1)))
sn=np.sort(P["snr"][:,[0,1,3,4,5]],1)[:,-1]
for a,z in ((0,3),(3,10),(10,30),(30,1e9)): m=(sn>=a)&(sn<z); b.append(dict(group=f"best signal/noise {a}-{z:g}",slides=int(m.sum()),right_valley_pct_180s=round(100*ok[m].mean(),1)))
for t,n in ((0,"Trishuli"),(1,"Budhi Gandaki")): b.append(dict(group="true valley "+n,slides=300,right_valley_pct_180s=round(100*ok[true==t].mean(),1)))
best=np.stack([M[:,v2==k].min(1) for k in (0,1)],1); marg=abs(best[:,0,q]-best[:,1,q])
for a,z in ((0,.02),(.02,.05),(.05,.1),(.1,1)): m=(marg>=a)&(marg<z); b.append(dict(group=f"misfit gap between valleys {a}-{z}",slides=int(m.sum()),right_valley_pct_180s=round(100*ok[m].mean(),1)))
for n in ("model","off"):
    for u in (sorted(set(E["model"])) if n=="model" else []): m=E["model"]==u; b.append(dict(group="true crust "+u,slides=int(m.sum()),right_valley_pct_180s=round(100*ok[m].mean(),1)))
B=pd.DataFrame(b); B.to_csv(OUT+"/bends_groups.csv",index=False); print(B.to_string())
fit=1-M.min(1); SETS=pickle.load(open(C+"/sets.pkl","rb")); r=[]
Nf=1-P["R"]["K2"].min(1); print("share of shaking explained at 180 s: made-up slides 5/50/95%",np.percentile(fit[:,3],[5,50,95]).round(2),"those with signal/noise>30",np.percentile(fit[sn>30,3],[5,50,95]).round(2),"noise only",np.percentile(Nf[:,3],[5,50,95]).round(2))
for n,x in X.items():
    m=x["M"]; C_=[i for i in x["comp"]]
    for k,T in enumerate(TIMES):
        j=int(m[:,k].argmin()); bb=[m[v2==w,k].min() for w in (0,1)]; loc={"2":(85.527,28.288),"1":(84.9345,28.5336)}[n[0]]
        ref=SETS[tuple(x["comp"])]; f0=1-ref[:,:,k].min(1); s0=sn>10
        r.append(dict(event=n+" UTC",true_valley=["Trishuli","Budhi Gandaki"][x["true"]],seconds=int(T),answer=["Trishuli","Budhi Gandaki"][v2[j]],right=bool(v2[j]==x["true"]),explained_best_Trishuli_pct=round(100*(1-bb[0]),1),explained_best_BudhiGandaki_pct=round(100*(1-bb[1]),1),answer_start_off_km=round(float(np.hypot((ll[j,0]-loc[0])*98,(ll[j,1]-loc[1])*111.2))),implied_volume_million_m3=round(float(x["A"][j,k])*1e11/2200/1e6,1),explained_pct_made_up_strong_median=round(100*float(np.median(f0[s0])),1),share_of_strong_made_up_explained_worse_pct=round(100*float((f0[s0]<1-m[:,k].min()).mean()),1),channels=" ".join(NAMES[i//3]+"-"+"ZNE"[i%3] for i in x["comp"])))
D=pd.DataFrame(r); D.to_csv(OUT+"/bends_events.csv",index=False); print(D.drop(columns=["channels","true_valley"]).to_string()); print("DONE")
