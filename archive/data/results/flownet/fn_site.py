
"""Step 6. Choose and test sensor sites for one valley (A or B). Same code and settings for both."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle, time, itertools, shapely, pyarrow.parquet as pq; from fn_model import *; from scipy.spatial import cKDTree
C,D,OUT,VAL=sys.argv[1:5]; NTR=NTE=int(sys.argv[5]) if len(sys.argv)>5 else 3000; K=20; t0=time.time()
def say(*a): print(round(time.time()-t0),"s",*a,flush=True)
g=Grid(C); wk=np.load(C+"/walk.npz"); tab,LV=wk["tab"],wk["LV"]; seed={"A":11,"B":22}[VAL]
def world(n,sd,speed=1.0,mobile=.5,zmin=4000.,smin=35.,bexp=(.4,.9),V=(1e6,2e8)):
    r=np.random.default_rng(sd); c,v,ar=sources(g,VAL,n,r,zmin,smin,bexp,V); return dict(c=c,v=v,ev=simulate(g,c,v,r,mobile=mobile,speed=speed),area=ar)
def draws(tau,p,k,sd):
    r=np.random.default_rng(sd); return [np.where(r.uniform(0,1,tau.shape)<p,tau,np.inf).astype(np.float32) for _ in range(k)]
def build(w,cand,sd,kind="post",delay=2.0,cap=60.,reach=1000.,det=1.0,p=.95,reps=3,late=None,radius=5000.,seis=None):
    """People-minutes per event for every site, for several draws of which sensors happen to work."""
    r=np.random.default_rng(sd); B=benefit(w["ev"],delay,cap)
    tau=tau_stream(w["ev"],cand,r,reach,det,1.1,late=late) if kind!="infra" else tau_infra(g,w["ev"],cand,r,radius,det,1.1)
    taus=draws(tau,p,reps,sd+1); M=np.concatenate([look(B,x) for x in taus]); perf=B[:,int(1/TSTEP)]
    o=dict(B=B,tau=taus,M=M,perfect=perf,reps=reps); 
    if seis is not None:
        s=[tau_seismic(g,w["c"],w["v"],np.random.default_rng(sd+50+i),**seis)[0] for i in range(reps)]; o["seis_tau"]=s; o["seis"]=np.concatenate([look(B,x[:,None])[:,0] for x in s])
    return o
def ev_mean(v,reps): return v.reshape(reps,-1).mean(0)
tr=world(NTR,seed); te=world(NTE,seed+1); cand=used_nodes([tr["ev"],te["ev"]]); cand=cand[g.dist[g.rep[cand]]>=g.dist[int(g.dev)]]
say("valley",VAL,"start area km2",round(tr["area"]),"candidate reaches",cand.size,"events reaching a river",np.mean([x is not None and x["n"].size>0 for x in te["ev"]]).round(2))
Mtr=build(tr,cand,seed+100); Mte=build(te,cand,seed+200); perf=float(Mte["perfect"].mean()); expo=np.array([x["pop"].sum() if x is not None else 0 for x in te["ev"]])
say("people in the flood per collapse mean %.0f median %.0f p95 %.0f; perfect alarm %.0f people-min"%(expo.mean(),np.median(expo),np.percentile(expo,95),perf))
S,Ftr=greedy(Mtr["M"],K); RU=rules(g,VAL,cand,K,tr["c"]); stem=RU.pop("_stem")
def rset(name,k): x=RU[name]; return x[k] if isinstance(x,dict) else x[:k]
rng=np.random.default_rng(5); RND=[rng.choice(cand.size,K,replace=False) for _ in range(200)]
rows=[]; 
for k in range(1,K+1):
    d=dict(sensors=k,greedy=value(Mte["M"],S[:k]).mean())
    for n in RU: d[n]=value(Mte["M"],rset(n,k)).mean()
    q=np.array([value(Mte["M"],x[:k]).mean() for x in RND]); d["R5 random, median"]=np.median(q); d["R5 random, best of 200"]=q.max(); rows.append(d)
cur=pd.DataFrame(rows); cur.insert(1,"perfect alarm at 1 min",perf); cur.round(0).to_csv(f"{OUT}/flownet_curve_{VAL}.csv",index=False)
say("curve, percent of perfect\n",(100*cur.set_index("sensors").div(perf)).loc[[1,2,3,5,10,20]].round(1).to_string())
# T0 brute force on a small list
top=list(dict.fromkeys(S[:8]+[x for n in RU for x in rset(n,6)]))[:26]; best=max(itertools.combinations(top,3),key=lambda s:value(Mtr["M"],list(s)).mean()); al=np.zeros(cand.size,bool); al[top]=True
s3,_=greedy(Mtr["M"],3,allow=al); T0=value(Mtr["M"],s3).mean()/value(Mtr["M"],list(best)).mean(); say("T0 greedy / brute force for 3 of",len(top),"sites: %.4f"%T0)
# data-dependent upper bound: value + sum of the k largest remaining gains
def bound(M,S,k,base=None): v=value(M,S[:k],base); gn=np.sort((np.maximum(M,v[:,None]).mean(0)-v.mean()))[::-1]; return v.mean()/(v.mean()+gn[:k].sum())
say("greedy is at least %.0f%% (5) and %.0f%% (10) of the best possible, training sample"%(100*bound(Mtr["M"],S,5),100*bound(Mtr["M"],S,10)))
def compare(Mt,base_tr,base_te,S,k,reps,label):
    a=ev_mean(value(Mt,S[:k],base_te),reps); rr={n:ev_mean(value(Mt,rset(n,k),base_te),reps) for n in RU}; bn=max(rr,key=lambda n:rr[n].mean()); b=rr[bn]; r=np.random.default_rng(9); ix=r.integers(0,a.size,(1000,a.size)); q=a[ix].mean(1)/b[ix].mean(1)-1
    return dict(valley=VAL,case=label,sensors=k,greedy=a.mean(),best_rule=bn,best_rule_value=b.mean(),gain_pct=100*(a.mean()/b.mean()-1),gain_low=100*np.percentile(q,2.5),gain_high=100*np.percentile(q,97.5),greedy_pct_of_perfect=100*a.mean()/perf)
T4=[compare(Mte["M"],None,None,S,k,Mte["reps"],"stream posts, no distant seismic") for k in (5,10,20)]
# distant seismic as background
SE=build(te,cand,seed+300,seis={}); SR=build(tr,cand,seed+400,seis={}); Ss,_=greedy(SR["M"],K,base=SR["seis"])
sonly=SE["seis"].mean(); say("distant seismic alone: %.1f%% of perfect; events caught %.0f%%"%(100*sonly/perf,100*np.mean([np.isfinite(x).mean() for x in SE["seis_tau"]])))
for k in (5,10,20): T4.append(compare(SE["M"],None,SE["seis"],Ss,k,SE["reps"],"stream posts added to distant seismic"))
for k in (5,10):
    x=T4[3 if k==5 else 4]; x["added_greedy"]=x["greedy"]-sonly; x["added_rule"]=x["best_rule_value"]-sonly
T4=pd.DataFrame(T4); T4.to_csv(f"{OUT}/flownet_T4_{VAL}.csv",index=False); say("T4\n",T4.round(1).to_string())
# other sensor types, 10 sites each, own best sites
ty=[]
def type_run(lab,**kw):
    a=build(tr,cand,seed+500,**kw); b=build(te,cand,seed+600,**kw); s,_=greedy(a["M"],10); ty.append(dict(valley=VAL,type=lab,pct5=100*value(b["M"],s[:5]).mean()/perf,pct10=100*value(b["M"],s).mean()/perf)); return a,b,s
type_run("stream post (geophone + radar level)"); ia,ib,_=type_run("infrasound array",kind="infra",det=2.0,p=.85); type_run("trip wire",reach=0.,det=.2,p=.9); type_run("river gauge, 10-min reports",reach=0.,det=0.,p=.9,late=10.)
MM=np.concatenate([Mtr["M"],ia["M"]],1); mm=np.concatenate([Mte["M"],ib["M"]],1); s,_=greedy(MM,10); ty.append(dict(valley=VAL,type=f"mixed posts and arrays ({sum(x>=cand.size for x in s)} arrays of 10)",pct5=100*value(mm,s[:5]).mean()/perf,pct10=100*value(mm,s).mean()/perf))
for d_ in (1.,3.,5.,7.):
    for vm in (1e6,5e6,1e7,2.7e7):
        q=np.mean([look(Mte["B"],tau_seismic(g,te["c"],te["v"],np.random.default_rng(i),delay=d_,vmin=vm)[0][:,None]).mean() for i in range(5)]); ty.append(dict(valley=VAL,type=f"distant seismic, delay {d_:.0f} min, from {vm/1e6:.0f} Mm3",pct5=np.nan,pct10=100*q/perf))
ty=pd.DataFrame(ty); ty.to_csv(f"{OUT}/flownet_types_{VAL}.csv",index=False); say("types\n",ty.round(1).to_string())
# robustness
rb=[]; S10=S[:10]; base10=value(Mte["M"],S10).mean()
def add(lab,v,ref=None,note=""): rb.append(dict(valley=VAL,test=lab,value=v,reference=ref,ratio_pct=(100*v/ref if ref else np.nan),note=note))
loss=[value(Mte["M"],[x for x in S10 if x!=y]).mean() for y in S10]; add("lose the most useful of 10 sensors",min(loss),base10,f"sensor chosen no. {int(np.argmin(loss))+1}"); add("lose one of 10, mean",np.mean(loss),base10)
S5=S[:5]; l5=[value(Mte["M"],[x for x in S5 if x!=y]).mean() for y in S5]; add("lose the most useful of 5 sensors",min(l5),value(Mte["M"],S5).mean())
two=np.concatenate([look(Mte["B"],second(x,S10)) for x in Mte["tau"]])[:,0].mean(); add("two of 10 sensors must agree",two,base10)
T2r=np.concatenate([look(Mte["B"],second(x,S[:20])) for x in Mte["tau"]])[:,0].mean(); add("two of 20 sensors must agree",T2r,value(Mte["M"],S[:20]).mean())
np_ok=g.NP.ravel()[g.rep[cand]]>0; sn,_=greedy(Mtr["M"],10,allow=np_ok); add("sites in Nepal only (10)",value(Mte["M"],sn).mean(),base10,f"{int(np_ok[S10].sum())} of the free 10 are in Nepal")
seg=pq.read_table(D+"/ov_segment.parquet",columns=["geometry"]).to_pandas(); co=shapely.get_coordinates(shapely.from_wkb(seg.geometry.values)); XY=np.column_stack([g.nx,g.ny])*30.; X=np.column_stack(g.tr.transform(co[:,0],co[:,1])); X=np.column_stack([(X[:,0]-g.T.c),(g.T.f-X[:,1])])
road=cKDTree(X).query(XY[cand])[0]; near=(road<2000)|(g.popz[cand,100]>20); sr,_=greedy(Mtr["M"],10,allow=near); add("sites within 2 km of a main road or with people (10)",value(Mte["M"],sr).mean(),base10,f"{int(near[S10].sum())} of the free 10 qualify")
def variant(lab,wkw={},bkw={}):
    a=world(NTR,seed,**wkw) if wkw else tr; b=world(NTE,seed+1,**wkw) if wkw else te; cc=cand
    x=build(a,cc,seed+700,**bkw); y=build(b,cc,seed+800,**bkw); s,_=greedy(x["M"],10); own=value(y["M"],s).mean(); fr=value(y["M"],S10).mean(); rr={n:value(y["M"],rset(n,10)).mean() for n in RU}; bn=max(rr,key=rr.get)
    r5={n:value(y["M"],rset(n,5)).mean() for n in RU}; g5=value(y["M"],S[:5]).mean()
    rb.append(dict(valley=VAL,test=lab,value=fr,reference=own,ratio_pct=100*fr/own,note=f"base network vs one re-chosen for this case; vs best rule ({bn[:2]}) 10: {100*(fr/rr[bn]-1):+.0f}%, 5: {100*(g5/max(r5.values())-1):+.0f}%; {100*fr/y['perfect'].mean():.0f}% of perfect")); return s
variant("flow speed x 0.67",dict(speed=.67)); variant("flow speed x 1.5",dict(speed=1.5))
variant("starts above 5000 m only",dict(zmin=5000.)); variant("starts above 3000 m, 30 deg",dict(zmin=3000.,smin=30.))
variant("volume exponent 0.4",dict(bexp=(.4,.4))); variant("volume exponent 0.9",dict(bexp=(.9,.9))); variant("only volumes >= 10 Mm3",dict(V=(1e7,2e8)))
variant("1 in 4 collapses runs on",dict(mobile=.25)); variant("every collapse runs on",dict(mobile=1.0))
for x in (.5,5.,10.): variant(f"delivery {x} min",{},dict(delay=x))
for x in (30.,120.): variant(f"cap {x:.0f} min",{},dict(cap=x))
for x in (0.,2000.): variant(f"post sees {x/1000:.0f} km upstream",{},dict(reach=x))
for x in (.5,5.): variant(f"alarm decision {x} min",{},dict(det=x))
for x in (.8,1.01): variant(f"catch chance {min(x,1):.2f}",{},dict(p=x))
say("variants done")
# who gets a useful warning and who can walk out
def outcome(w,tau,delay=2.0,react=3.0):
    tot=warn=ten=esc=0.; 
    for e,x in enumerate(w["ev"]):
        if x is None or x["n"].size==0: continue
        k=x["h"]>0
        if not k.any(): continue
        n,hh,t=x["n"][k],x["h"][k],x["t"][k]; li=np.minimum(np.searchsorted(LV,hh+2),LV.size-1); hb=np.minimum((hh/5).astype(int),tab.shape[2]-1); p=tab[li,n,hb,-1]; u=t-tau[e]-delay
        tot+=p.sum(); warn+=p[u>0].sum(); ten+=p[u>=10].sum(); q=np.floor(u-react); j=np.clip(np.where(np.isfinite(q),q,-1),-1,tab.shape[3]-2).astype(int); y=tab[li,n,hb,np.maximum(j,0)]; esc+=y[j>=0].sum()
    return tot,warn,ten,esc
wo=[]
def out(lab,tau,**kw): t,a,b,c=outcome(te,tau,**kw); wo.append(dict(valley=VAL,alarm=lab,people_per_collapse=t/NTE,any_warning_pct=100*a/t,ten_min_pct=100*b/t,can_walk_out_pct=100*c/t)); return c/t
pt=np.ones(NTE); out("no alarm at all (nobody told)",np.full(NTE,np.inf)); out("perfect: 1 min after collapse",pt)
for r_ in (1.,5.,10.): out(f"perfect, {r_:.0f} min to react",pt,react=r_)
for k in (1,3,5,10,20): out(f"{k} stream posts, chosen",Mte["tau"][0][:,S[:k]].min(1))
for n in RU: out(f"5 stream posts, {n}",Mte["tau"][0][:,rset(n,5)].min(1)); out(f"10 stream posts, {n}",Mte["tau"][0][:,rset(n,10)].min(1))
out("distant seismic only (3 min)",SE["seis_tau"][0]); out("distant seismic + 5 posts",np.minimum(SE["seis_tau"][0],SE["tau"][0][:,Ss[:5]].min(1))); out("distant seismic + 10 posts",np.minimum(SE["seis_tau"][0],SE["tau"][0][:,Ss[:10]].min(1)))
out("alarm 38 min after collapse (as on 26 Aug 2026)",np.full(NTE,38.))
wo=pd.DataFrame(wo); wo.to_csv(f"{OUT}/flownet_people_{VAL}.csv",index=False); say("people\n",wo.round(1).to_string())
# added after the trial run: only people reached within 60 min
def nearw(w,lim=60.):
    o=[]
    for x in w["ev"]:
        if x is None or x["n"].size==0: o.append(x); continue
        y=dict(x); k=x["t"]<=lim; y["pop"]=np.where(k,x["pop"],0.); y["h"]=np.where(k,x["h"],0.); o.append(y)
    return dict(w,ev=o)
ntr,nte=nearw(tr),nearw(te); Ntr=build(ntr,cand,seed+100); Nte=build(nte,cand,seed+200); nperf=float(Nte["perfect"].mean()); Sn,_=greedy(Ntr["M"],K)
NSE=build(nte,cand,seed+300,seis={}); NSR=build(ntr,cand,seed+400,seis={}); Sns,_=greedy(NSR["M"],K,base=NSR["seis"]); nso=NSE["seis"].mean(); rr=[]
for k in range(1,K+1):
    d=dict(valley=VAL,sensors=k,chosen_for_near=100*value(Nte["M"],Sn[:k]).mean()/nperf,chosen_for_main_score=100*value(Nte["M"],S[:k]).mean()/nperf)
    for n in RU: d[n]=100*value(Nte["M"],rset(n,k)).mean()/nperf
    d["distant seismic only"]=100*nso/nperf; d["distant seismic + chosen"]=100*value(NSE["M"],Sns[:k],NSE["seis"]).mean()/nperf; rr.append(d)
nc=pd.DataFrame(rr); nc.to_csv(f"{OUT}/flownet_near_curve_{VAL}.csv",index=False); say("NEAR percent of perfect; perfect =",round(nperf),"people-min\n",nc.set_index("sensors").iloc[:,1:].loc[[1,2,3,5,10,20]].round(1).to_string())
perf_keep=perf; perf=nperf
NT=[compare(Nte["M"],None,None,Sn,k,3,"near people: stream posts") for k in (5,10,20)]+[compare(NSE["M"],None,NSE["seis"],Sns,k,3,"near people: posts added to distant seismic") for k in (5,10,20)]; perf=perf_keep
pd.DataFrame(NT).to_csv(f"{OUT}/flownet_near_T4_{VAL}.csv",index=False); say("near T4\n",pd.DataFrame(NT).round(1).to_string())
te_keep=te; te=nte; wo=[]
out("perfect: 1 min after collapse",pt)
for r_ in (1.,5.,10.): out(f"perfect, {r_:.0f} min to react",pt,react=r_)
for k in (1,3,5,10,20): out(f"{k} stream posts, chosen for near people",Nte["tau"][0][:,Sn[:k]].min(1))
for k in (5,10): out(f"{k} stream posts, chosen for main score",Nte["tau"][0][:,S[:k]].min(1))
for n in RU: out(f"10 stream posts, {n}",Nte["tau"][0][:,rset(n,10)].min(1))
out("distant seismic only (3 min)",NSE["seis_tau"][0])
for k in (5,10,20): out(f"distant seismic + {k} posts",np.minimum(NSE["seis_tau"][0],NSE["tau"][0][:,Sns[:k]].min(1)))
out("alarm 38 min after collapse (as on 26 Aug 2026)",np.full(NTE,38.))
wo=pd.DataFrame(wo); wo.to_csv(f"{OUT}/flownet_near_people_{VAL}.csv",index=False); say("near people\n",wo.round(1).to_string()); te=te_keep
lossn=[value(Nte["M"],[x for x in Sn[:10] if x!=y]).mean() for y in Sn[:10]]; add("near people: lose the most useful of 10 sensors",min(lossn),value(Nte["M"],Sn[:10]).mean())
snp,_=greedy(Ntr["M"],10,allow=np_ok); add("near people: sites in Nepal only (10)",value(Nte["M"],snp).mean(),value(Nte["M"],Sn[:10]).mean(),f"{int(np_ok[Sn[:10]].sum())} of the free 10 are in Nepal")
srn,_=greedy(Ntr["M"],10,allow=near); add("near people: sites within 2 km of a main road or with people (10)",value(Nte["M"],srn).mean(),value(Nte["M"],Sn[:10]).mean(),f"{int(near[Sn[:10]].sum())} of the free 10 qualify")
two=np.concatenate([look(Nte["B"],second(x,Sn[:10])) for x in Nte["tau"]])[:,0].mean(); add("near people: two of 10 sensors must agree",two,value(Nte["M"],Sn[:10]).mean())
# by place: walking and warning, perfect alarm and 10 posts
def byplace(w,tau,react=3.,delay=2.):
    a=np.zeros((g.nn,3))
    for e,x in enumerate(w["ev"]):
        if x is None or x["n"].size==0: continue
        k=x["h"]>0; n,hh,t=x["n"][k],x["h"][k],x["t"][k]
        if n.size==0: continue
        li=np.minimum(np.searchsorted(LV,hh+2),LV.size-1); hb=np.minimum((hh/5).astype(int),tab.shape[2]-1); p=tab[li,n,hb,-1]; u=t-tau[e]-delay; q=np.floor(u-react); j=np.clip(np.where(np.isfinite(q),q,-1),-1,tab.shape[3]-2).astype(int); y=np.where(j>=0,tab[li,n,hb,np.maximum(j,0)],0)
        a[n,0]+=p; a[n,1]+=y; a[n,2]+=p*np.clip(np.where(np.isfinite(u),u,0),0,None)
    return a
bp=byplace(te,pt); b10=byplace(te,Mte["tau"][0][:,S10].min(1))
# sirens, mobile network blocked: a siren serves reaches within 1 km of it
def useful(w,tau,delay=.5,cap=60.):
    u=np.zeros(g.nn)
    for e,x in enumerate(w["ev"]):
        if x is None or x["n"].size==0: continue
        u[x["n"]]+=x["pop"]*np.clip(np.where(np.isfinite(tau[e]),x["t"]-tau[e]-delay,0),0,cap)
    return u/len(w["ev"])
UA=useful(tr,Mtr["tau"][0][:,S10].min(1)); UE=useful(te,Mte["tau"][0][:,S10].min(1)); nb=cKDTree(XY[cand]).query_ball_point(XY[cand],1000); left=UA.copy(); SI=[]; sc=[]; cov=np.zeros(g.nn,bool)
for _ in range(60):
    gn=np.array([left[cand[j]].sum() for j in nb]); j=int(np.argmax(gn)); SI.append(j); left[cand[nb[j]]]=0; cov[cand[nb[j]]]=True; sc.append(100*UE[cov].sum()/UE.sum())
pd.DataFrame(dict(valley=VAL,sirens=np.arange(1,61),people_minutes_pct=sc)).to_csv(f"{OUT}/flownet_sirens_{VAL}.csv",index=False); say("sirens only (mobile blocked): share of people-minutes kept",{k:round(sc[k-1]) for k in (1,5,10,20,40,60)})
for k in (5,10,20): add(f"mobile network blocked, {k} sirens",sc[k-1]/100*UE.sum(),UE.sum(),"share of 10-sensor people-minutes that sirens alone deliver")
rb=pd.DataFrame(rb); rb.to_csv(f"{OUT}/flownet_robustness_{VAL}.csv",index=False); say("robustness\n",rb.round(1).to_string())
pickle.dump(dict(cand=cand,S=S,Ss=Ss,RU=RU,stem=stem,curve=cur,perf=perf,bp=bp,b10=b10,SI=SI,sc=sc,sn=sn,sr=sr,Sn=Sn,Sns=Sns,nperf=nperf,nc=nc,expo=expo,T0=T0,tr_c=tr["c"],te_c=te["c"],te_v=te["v"],src_area=tr["area"],NTE=NTE,seis_only=float(sonly),hit=np.bincount(np.concatenate([x["n"] for x in te["ev"] if x is not None]),minlength=g.nn),test_minutes=ev_mean(value(Mte["M"],S10),3),perfect_minutes=Mte["perfect"]),open(f"{C}/site_{VAL}.pkl","wb")); print("DONE",round(time.time()-t0))
