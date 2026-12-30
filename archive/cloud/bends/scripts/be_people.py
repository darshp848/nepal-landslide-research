"""Step 4: whom each method would warn. Arrival times + error circle, matching, both together, warn both valleys."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; from fn_model import sources,simulate,NH; import pandas as pd
OUT="./work/results/bends"; g=Grid(FN); Z=pickle.load(open(C+"/lib.pkl","rb")); P=pickle.load(open(C+"/paper.pkl","rb")); rng=np.random.default_rng(41); E=Z["E"]["main"]; true=P["true"]; val=Z["valley"][:2*NL]
# warning zones from 1,500 separate simulated collapses per valley
Zp=[]; zone=[]
for v in "AB":
    c,V,_=sources(g,v,1500,rng,V=(5e6,2e8)); ev=simulate(g,c,V,rng); H=[[] for _ in range(g.nn)]
    for x in ev:
        if x is None: continue
        for n,h in zip(x["n"],x["h"]):
            if h>0: H[n].append(h)
    w=np.zeros(g.nn)
    for n,h in enumerate(H):
        if len(h)>=15: w[n]=g.popz[n,min(NH-1,int(np.percentile(h,95)))]
    zone.append(w)
zone=np.array(zone); print("people in warning zone Trishuli, Budhi Gandaki, both",zone.sum(1).round(),np.maximum(*zone).sum().round())
ev=simulate(g,E["cell"],E["V"],rng); F=np.zeros((600,g.nn),np.float32)
for i,x in enumerate(ev):
    if x is not None and x["n"].size: np.maximum.at(F[i],x["n"],x["pop"])
tot=F.sum(1); print("slides that flood somebody",(tot>0).mean().round(3),"mean flooded",tot.mean().round())
# arrival times
ST={"KKN":(85.279,27.80),"KTNP2":(85.315,27.712),"KNSET":(85.3025,27.6534),"EVN":(86.811651,27.95865),"SHL":(91.855949,25.566816)}
XY=np.array([g.tr.transform(*p) for p in ST.values()])/1000; pos=lambda c:np.column_stack([g.T.c+(c%g.w+.5)*30,g.T.f-(c//g.w+.5)*30])/1000
A,B,_=start_cells(g); cand=np.concatenate([rng.choice(A,4000),rng.choice(B,4000)]); cv=np.repeat([0,1],4000); T=np.hypot(*(pos(cand)[:,None]-XY[None]).transpose(2,0,1))/5.8
def circle(use):
    W=np.ones((600,2),bool); ns=np.zeros(600,int); area=np.full(600,np.nan)
    for i in range(600):
        d=np.hypot(*(pos(E["cell"][i:i+1])-XY).T); h=np.array([k in use for k in ST])&(d<=100*np.sqrt(E["V"][i]/27e6)); ns[i]=h.sum()
        if h.sum()<3: continue
        t=d[h]/(5.8*rng.normal(1,.03))+rng.normal(0,1.5,h.sum())+rng.exponential(2,h.sum()); r=t-T[:,h]; r=r-r.mean(1,keepdims=True); x=(r**2).sum(1)/2.5**2; ok=x<=x.min()+4.61; W[i]=[ok[cv==0].any(),ok[cv==1].any()]; area[i]=ok.mean()
    return W,ns,area
def named(conf,q=3):
    M=P["R"][conf][0][:,:,q]; k=val[M.argmin(1)]; W=np.zeros((600,2),bool); W[np.arange(600),k]=True; return W
dk=np.hypot(*(pos(E["cell"])[:,None]-XY[None]).transpose(2,0,1)); hr=dk<=100*np.sqrt(E["V"]/27e6)[:,None]; use=np.array([k!="EVN" for k in ST])
ph=1-.1**hr.sum(1); phn=1-.1**(hr&use).sum(1)      # chance that at least one station hears the slide; each works 90 % of the time, as in the first-station rule
print("share of slides heard",ph.mean(),"without EVN",phn.mean(),"by range alone",hr.any(1).mean())
def score(n,W,t):
    p=np.ones(600) if "perfectly" in n else (phn if "without EVN" in n else ph)
    z=np.where(W[:,:1],zone[0],0); z=np.maximum(z,np.where(W[:,1:],zone[1],0)); fl=F>0; need=p*np.maximum(z-F,0).sum(1); miss=p*np.where(z>0,0,F).sum(1)+(1-p)*F.sum(1); right=W[np.arange(600),true]
    return dict(method=n,slides_heard_pct=100*p.mean(),seconds_after_start=t,right_valley_warned_pct=100*(p*right).mean(),both_valleys_warned_pct=100*(p*W.all(1)).mean(),people_warned=(p*z.sum(1)).mean(),warned_needlessly_per_slide=need.mean(),flooded_per_slide=tot.mean(),missed_per_slide=miss.mean(),missed_pct_of_flooded=100*miss.sum()/tot.sum())
mA="main: KKN up+north, EVN, SHL"; mL="KKN up+north, SHL (no EVN)"; Wc,ns,ar=circle(list(ST)); Wl,nl,_=circle(["KKN","KTNP2","KNSET","SHL"]); print("stations that hear: share with >=3",(ns>=3).mean(),"without EVN",(nl>=3).mean(),"median share of start area inside the circle",np.nanmedian(ar)); R=[]
W1=named(mA); W2=named(mL); perfect=np.zeros((600,2),bool); perfect[np.arange(600),true]=True
R+= [score("warn both valleys at any alarm",np.ones((600,2),bool),32),score("arrival times + error circle, stations of 26 August",Wc,60),score("arrival times + error circle, without EVN",Wl,60),score("matching, stations of 26 August",W1,180),score("matching, without EVN",W2,180)]
def inter(W,X): Y=W&X; Y[~Y.any(1)]=W[~Y.any(1)]; return Y
R+= [score("matching inside the error circle, stations of 26 August",inter(Wc,W1),180),score("valley known perfectly (limit)",perfect,0)]
T_=pd.DataFrame(R).round(1); T_.to_csv(OUT+"/bends_people.csv",index=False); print(T_.to_string()); s,m=R[1],R[3]
print("M4: needless cut %",100*(1-m["warned_needlessly_per_slide"]/s["warned_needlessly_per_slide"]),"extra missed points",m["missed_pct_of_flooded"]-s["missed_pct_of_flooded"]); np.savez(C+"/zone.npz",zone=zone); print("DONE")
