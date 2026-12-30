"""Counts for the ORIGINAL version's runs, by both rules. Reads raw json only; changes nothing.
camorig_score.py CAMJOB RUNS_FOLDER OUT.json"""
import sys, json, os, importlib.util, subprocess
from statistics import median
import numpy as np, cv2
CAM, RUNS, OUT = sys.argv[1:4]
def load(v):
    p=f"{CAM}/{v}/slopecam/scripts/trials.py"
    sp=importlib.util.spec_from_file_location("trials_"+v,p); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
TN=load("new")
for k in [k for k in sys.modules if k.startswith("slopecam")]: del sys.modules[k]
sys.path[:]=[p for p in sys.path if "/new/slopecam" not in p]
TO=load("orig")
import slopecam.sim as S
assert "/orig/" in S.__file__
def hidden_exact(w,L):                       # copy of the cloud lines of sim.Picture, same random stream
    r=np.random.default_rng([w["seed"],7])
    lo=S.fractal(r,S.H//16+8,S.W//16+8,1.6,1/150)
    tau=np.full_like(lo,w["haze"]*L/3000)
    if w["cover"]>0:
        q=np.quantile(lo,1-w["cover"]) if w["cover"]<1 else -9
        tau=tau+w["tau"]*(1/(1+np.exp(-(lo-q)/0.12)))*np.exp(0.25*S.fractal(r,*lo.shape,1.2,1/60))
    t=np.exp(-tau).astype(np.float32)
    return float((t[700//16:2200//16,1000//16:3000//16]<0.3).mean())
def snow_exact(sc,w):
    if not w["snow"]>-1.5: return 0.0
    el=np.linspace(1.2,-1.2,S.H//4,dtype=np.float32)[:,None]
    m=np.clip((sc.snowline*0.8+el+w["snow"])/0.3,0,1)
    m=cv2.resize(m,(S.W,S.H))*np.clip((sc.nrm[1]-0.15)/0.2,0,1)
    return float(m[700:2200,1000:3000].mean())
runs=[]; exact={}
for i in range(8):
    f=f"{RUNS}/j2_{i}.json"
    if not os.path.exists(f): continue
    o=json.load(open(f)); W=S.Weather(o["seed"],30).rows; L=o["logs"]["main"]
    assert len(L)==len(o["hours"])==len(W)==330 and len(o["trials"])==5 and all(a["t"]==b["t"]==c["t"] for a,b,c in zip(L,o["hours"],W))
    sc=None; hx=[]; sx=[]; worst=0
    for h,w in zip(o["hours"],W):
        x=hidden_exact(w,o["dist"]); assert round(x,3)==h["hidden"],(i,h,x); hx.append(x)
        s=h["snow"]
        if s==0 and w["snow"]>-1.5:           # saved as 0.000: get the unrounded value
            sc=sc or S.Scene(o["seed"],o["dist"]); s=snow_exact(sc,w); assert round(s,3)==0
        sx.append(s)
    o2=dict(o,hours=[dict(h,hidden=a,snow=b) for h,a,b in zip(o["hours"],hx,sx)])
    st=[l["state"] for l in L]
    base={l["t"]:set(l["moved"]) for l in L}
    trials=[]
    for b in o["trials"]:
        lg=b["logs"]["main"]
        # usable from exact values must agree with the count the run itself made
        us=sum(x<=0.5 for x,h in zip(hx,o["hours"]) if 0<h["t"]-b["t"]<=24); assert us==b["usable"]
        n=next((l for l in lg if 0<l["t"]-b["t"]<=24 and l["state"]=="MOVED" and l["zone"] in o["truly"] and l["zone"] not in base[l["t"]]),None)
        a=next((l for l in lg if (set(l["moved"])-base.get(l["t"],set()))&set(o["truly"])),None)
        trials.append(dict(shift_day0=int(b["t"]//24),usable_pictures=us,counts=us>=3,found_new_rule=n is not None,hours_new=None if n is None else n["t"]-b["t"],
            found_old_rule=a is not None,hours_old=None if a is None else a["t"]-b["t"]))
    eps=[]; last=-99
    for l in L:
        if l["state"]=="MOVED":
            if l["t"]-last>=24: eps.append([])
            eps[-1].append(l); last=l["t"]
    E=[]
    for e in eps:
        z=[l["zone"] for l in e]; big=max(e,key=lambda l:np.hypot(*l["move"][l["zone"]]))
        E.append(dict(scene=i,km=int(o["dist"]/1000),first_day0=int(e[0]["t"]//24),first_hour=int(e[0]["t"]%24),last_day0=int(e[-1]["t"]//24),last_hour=int(e[-1]["t"]%24),
            pictures=len(e),named_zones=sorted(set(z)),all_flagged_zones=sorted({q for l in e for q in l["moved"]}),largest_move_cm=round(float(np.hypot(*big["move"][big["zone"]])),2),
            zones_in_side_branch_block=o["truly"]))
    hs=[(x,s) for x,s in zip(hx,st) if x>0.5]; cl=[s for x,q,s in zip(hx,sx,st) if x<0.2 and q==0]
    sN=TN.summary(o,"main"); sE=TN.summary(o2,"main"); sO=TO.summary(o,"main")
    assert sE["found"]==sum(t["found_new_rule"] and t["counts"] for t in trials) and sE["all_found"]==sum(t["found_new_rule"] for t in trials)
    assert sO["found"]==sum(t["found_old_rule"] and t["counts"] for t in trials) and sE["false"]==len(E)
    assert sE["hidden"]==len(hs) and sE["hidden_said"]==sum(s=="CANNOT_SEE" for _,s in hs) and sE["clear"]==len(cl)
    runs.append(dict(scene=i,seed=o["seed"],km=int(o["dist"]/1000),new_rule_exact=sE,new_rule_as_saved=sN,old_rule=sO,trials=trials,false_episodes=E,
        states={k:st.count(k) for k in sorted(set(st))},rounded_half=[round(x,6) for x in hx if round(x,3)==0.5]))
def tot(km,key,q): return sum(r[key][q] for r in runs if r["km"]==km)
res=dict(version="original",commit_for_seeds="64e44fd4bc087f4613c787b9c6505e0a31ffc3a2",runs_done=len(runs),by_distance={},runs=runs)
for km in (2,3):
    R=[r for r in runs if r["km"]==km]
    if not R: continue
    res["by_distance"][f"{km} km"]={key:dict(found=tot(km,key,"found"),counting=tot(km,key,"trials"),found_all=tot(km,key,"all_found"),all=tot(km,key,"all_trials"),
        false_each=[r[key]["false"] for r in R],hidden_said=tot(km,key,"hidden_said"),hidden=tot(km,key,"hidden"),clear_wrong=tot(km,key,"clear_wrong"),clear=tot(km,key,"clear"),
        moved_pictures=tot(km,key,"moved_pictures"),wrong_in_side_runs=tot(km,key,"wrong"),scatter_middle=median(r[key]["scatter_med"] for r in R),scatter_worst=max(r[key]["scatter_max"] for r in R)) for key in ("new_rule_exact","new_rule_as_saved","old_rule")}
    # the worst per-zone figure and middle by scene
    res["by_distance"][f"{km} km"]["scatter_by_scene"]=[round(r["new_rule_exact"]["scatter_med"],3) for r in R]
fs=[f"{RUNS}/j2_{r['scene']}.json" for r in runs]
for v in ("new","orig"):
    c=subprocess.run([sys.executable,f"{CAM}/{v}/slopecam/scripts/score.py",*fs],capture_output=True,text=True); res["score_py_"+v]=c.stdout if c.returncode==0 else "FAILED\n"+c.stderr
json.dump(res,open(OUT,"w"),indent=1)
print(json.dumps(res["by_distance"],indent=1)); print(res["score_py_new"]); print(res["score_py_orig"])
for r in runs:
    print(r["scene"],r["km"],"km",r["states"],"half-rounded",r["rounded_half"])
    for t in r["trials"]: print("   ",t)
    for e in r["false_episodes"]: print("   FALSE",e)
