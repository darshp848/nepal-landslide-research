"""Counts for the six hard cases. Reads raw json only.  hardold_score.py CAMJOB RUNS OUT.json
Rules fixed before any result was read:
 usable picture = true hidden share <= 0.5; clear day = at least 3 usable pictures of 11 (as in PASS_MARKS M1); also shown: days with any usable picture.
 right MOVED = state MOVED with a zone of the block among the flagged zones (the run's own "hit").
 false MOVED = MOVED while nothing had moved yet, or flagged zones that touch no part of the block at all.
 verdict = STILL or MOVED."""
import sys, json, os
CAM,RUNS,OUT=sys.argv[1:4]
S=f"{CAM}/orig/slopecam"; sys.path.insert(0,S+"/scripts")
import numpy as np
from trials import Scene, Weather, layout_for
from scenarios import CASES
res={}
for c in "creep1 creep5 jump gap knock snowstart".split():
    f=f"{RUNS}/hard_{c}.json"
    if not os.path.exists(f): continue
    o=json.load(open(f)); L=o["log"]; days,mv,kw=CASES[c]; W=Weather(o["seed"],days,**kw).rows
    assert len(L)==days*11==len(W) and all(a["t"]==b["t"] for a,b in zip(L,W))
    sc=Scene(o["seed"],3000.0); lay=layout_for(sc,o["seed"])
    touch=[z for z in range(lay.nz) if sc.mask(*lay.xy[lay.zone==z].T).max()>0]
    D=[]
    for d in range(days):
        g=[l for l in L if int(l["t"]//24)==d]; m=[l["measured"] for l in g if l["measured"] is not None]
        D.append(dict(day0=d,true_cm=[g[0]["true"],g[-1]["true"]],usable=sum(l["hidden"]<=.5 for l in g),measured=float(np.median(m)) if m else None,n_measured=len(m),
            **{s:sum(l["state"]==s for l in g) for s in ("CANNOT_SEE","LEARNING","STILL","MOVED")},right_moved=sum(l["state"]=="MOVED" and l["hit"] for l in g),
            measured_when_moved=[l["measured"] for l in g if l["state"]=="MOVED" and l["measured"] is not None],restarted=any(l["notes"] for l in g)))
    F=[]
    for l in L:
        if l["state"]!="MOVED": continue
        off=l["moved"] if l["true"]==0 else [z for z in l["moved"] if z not in touch]
        if off: F.append(dict(day0=int(l["t"]//24),hour=int(l["t"]%24),before_any_movement=l["true"]==0,named_zone=l["zone"],named_is_false=l["zone"] in off,false_zones=off,cm=[round(float(np.hypot(*l["move"][z])),1) for z in off]))
    pan=np.array([w["pan"] for w in W]); j=int(np.argmax(np.hypot(*np.diff(pan,axis=0).T)))+1
    res[c]=dict(seed=o["seed"],block_zones=o["truly"],touching_zones=touch,biggest_camera_jump=dict(day0=int(W[j]["t"]//24),hour=int(W[j]["t"]%24),px=float(np.hypot(*(pan[j]-pan[j-1])))),days=D,false_moved=F)
json.dump(res,open(OUT,"w"),indent=1)
for c,r in res.items():
    print("==",c,r["seed"],"block",r["block_zones"],"touch",r["touching_zones"],"jump",r["biggest_camera_jump"])
    for d in r["days"]: print("  d",d["day0"],"true",[round(x,1) for x in d["true_cm"]],"usable",d["usable"],"meas",None if d["measured"] is None else round(d["measured"],1),"CS",d["CANNOT_SEE"],"L",d["LEARNING"],"S",d["STILL"],"M",d["MOVED"],"right",d["right_moved"],"R" if d["restarted"] else "")
    for x in r["false_moved"]: print("   FALSE",x)
