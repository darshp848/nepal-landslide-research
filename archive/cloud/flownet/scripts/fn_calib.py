
"""Step 2b. Fit the travel-time model to events before 2026; leave-one-event-out check (test T1)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, pandas as pd; from scipy.optimize import least_squares; from fn_core import flow
C=sys.argv[1]; OUT=sys.argv[2]
# kind, event, place, value (min, m/s or m3/s), distance (km from path file unless given), relative sigma, status
OBS=[("t","chamoli","Rishiganga HPP (Raini)",10.0,None,.30,"inferred: satellite image at 05:01 UTC, start 04:51:17 (Shugar 2021)"),
("t","chamoli","Tapovan barrage",15.0,None,.10,"reported (Cook 2021, via Petley blog)"),
("t","chamoli","Joshimath (Vishnuprayag)",37.0,None,.20,"inferred: satellite image at 05:28 UTC (Shugar 2021)"),
("v","chamoli","Rishiganga HPP (Raini)",25.0,None,.25,"reported (Shugar 2021)"),
("v","chamoli","Tapovan barrage",16.0,None,.25,"reported (Shugar 2021)"),
("q","chamoli","Rishiganga HPP (Raini)",11200.0,None,.35,"reported 8,200-14,200 (Shugar 2021)"),
("q","chamoli","Tapovan barrage",3900.0,None,.35,"reported 2,900-4,900 (Shugar 2021)"),
("t","seti","Kharapani",28.0,None,.10,"reported 09:38, start 09:09:56 (SANDRP; Stark and Ekstrom)"),
("t","seti","Seti dam, Pokhara",85.0,None,.20,"reported 10:35 (SANDRP); place +/- 2 km"),
("t","lhonak","Chungthang",122.0,None,.10,"reported 22:30 at ITBP camp (7.1 km) to 00:30-00:35 (Sattar 2025); timed from the camp"),
("q","lhonak","Chungthang",5340.0,None,.35,"modelled (Sattar 2025)")]
EV={"chamoli":dict(V=27e6,Q0=None,base=.01),"seti":dict(V=22e6,Q0=None,base=.02),"lhonak":dict(V=50e6,Q0=5e4,base=.06)}
P={k:np.load(f"{C}/path_{k}.npz") for k in EV}
def pred(th,ob):
    c,X0,p=np.exp(th); o=[]
    for k,e in EV.items():
        z=P[k]; v,t,Q=flow(z["d"],z["z"],e["V"],c,X0,p,Q0=e["Q0"],base=e["base"],acc_km2=z["a"]); pts=json.loads(str(z["pts"]))
        for x in ob:
            if x[1]!=k: continue
            dd=(x[4]*1000 if x[4] else pts[x[2]][0])
            if x[0]=="t": o.append((x,(np.interp(dd,z["d"],t)-(np.interp(7120.,z["d"],t) if k=="lhonak" else 0))/60))
            if x[0]=="v": m=abs(z["d"]-dd)<1500; o.append((x,float(np.median(v[m]))))
            if x[0]=="q": o.append((x,np.interp(dd,z["d"],Q)))
    return o
PRI=np.log([1.0,2000.0,1.3]); SP=np.array([.4,1.0,.4])   # weak priors: published speed law; decay length and power wide
def res(th,ob): return np.concatenate([[np.log(m/x[3])/x[5] for x,m in pred(th,ob)],(th-PRI)/SP])
def fit(ob): return least_squares(res,PRI,args=(ob,)).x
th=fit(OBS); print("all events: c %.2f X0 %.0f m p %.2f"%tuple(np.exp(th)))
rows=[]
for k in EV:
    t2=fit([x for x in OBS if x[1]!=k]); print("without",k,"c %.2f X0 %.0f m p %.2f"%tuple(np.exp(t2)))
    a=dict((x[:3],m) for x,m in pred(th,OBS)); b=pred(t2,OBS)
    for x,m in b:
        if x[1]==k: rows.append(dict(event=k,place=x[2],kind={"t":"arrival, min","v":"speed, m/s","q":"peak flow, m3/s"}[x[0]],observed=x[3],status=x[6],fitted=a[x[:3]],left_out=m,log_err=np.log(m/x[3])))
T=pd.DataFrame(rows); A=T[T.kind=="arrival, min"].copy()
ev=A.groupby("event").log_err.mean(); sig=float(np.sqrt((A.log_err**2).mean())); sig_ev=float(np.sqrt((ev**2).mean()))
S=max(sig,.25); A["in90"]=abs(A.log_err)<=1.645*S
med=float(np.median(np.abs(np.exp(A.log_err)-1)))
print(T.drop(columns="status").round(2).to_string()); print("arrival rms log error %.2f, event means"%sig,ev.round(2).to_dict(),"sigma used %.2f"%S)
print("T1 median abs error %.0f%% (mark 35%%), inside 90%% range %d/%d"%(100*med,A.in90.sum(),len(A)))
T=T.round(3); T.to_csv(OUT+"/flownet_calibration.csv",index=False)
json.dump(dict(c=float(np.exp(th[0])),X0=float(np.exp(th[1])),p=float(np.exp(th[2])),sigma=S,sigma_raw=sig,T1_median=med,T1_in90=int(A.in90.sum()),T1_n=len(A)),open(C+"/calib.json","w"),indent=1)
