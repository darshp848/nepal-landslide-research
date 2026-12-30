
"""Step 4. Tests T2 and T3: frozen travel-time model on 26 Aug 2026 and 11 Oct 2026. Nothing is fitted here."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle; from fn_model import *
C=sys.argv[1]; OUT=sys.argv[2]; g=Grid(C); rng=np.random.default_rng(2026); N=2000
A=dict(lo=85.527,la=28.288,V=lambda:rng.uniform(78e6,132e6,N),vm=1e8,pts=[("Gyirong port / Rasuwagadhi",85.3785,28.2772,7.7,6.2,9.2),("Timure",85.372,28.262,12,8,16),("Syabrubesi",85.345,28.162,18,12.8,22.8),("Betrawati",85.185,27.972,48,42.8,52.8),("Devighat / Tadi",85.118,27.862,88,82.8,92.8),("Galchhi",85.003,27.796,108,102.8,112.8),("Devghat",84.43,27.742,358,352.8,362.8)])
B=dict(lo=84.9345,la=28.5336,V=lambda:np.exp(rng.uniform(np.log(6e6),np.log(21e6),N)),vm=11.2e6,pts=[("Syar river (8.7 km)",None,8700,3,2,4),("Salleri",84.8856,28.3624,12,7,17)])
rows=[]; keep={}
for name,E in (("26 Aug 2026, Trishuli",A),("11 Oct 2026, Budhi Gandaki",B)):
    c=g.cell(E["lo"],E["la"]); V=E["V"](); base=np.exp(rng.uniform(np.log(.05),np.log(.12),N))
    ev=simulate(g,np.full(N,c),V,rng,fix=dict(mob=np.ones(N,bool),q0=base)); mid=simulate(g,np.array([c]),np.array([E["vm"]]),rng,fix=dict(mob=np.ones(1,bool),f=np.ones(1),qf=np.ones(1),q0=np.array([.08])))[0]
    P=path(g.down,c); d=np.concatenate([[0],np.cumsum(np.hypot(np.diff(P//g.w),np.diff(P%g.w))*30)])
    for pl,lo,la,ob,l,u in E["pts"]:
        if lo is None: dd=la
        else: i=g.cell(lo,la); dd=d[int(np.argmin(np.hypot(P//g.w-i//g.w,P%g.w-i%g.w)))]
        t=np.array([np.interp(dd,x["D"],x["TT"]) for x in ev]); q5,q50,q95=np.percentile(t,[5,50,95]); m=float(np.interp(dd,mid["D"],mid["TT"]))
        hh=np.array([np.interp(dd,x["d"],x["h"]) for x in ev]); h5,h50,h95=np.percentile(hh,[5,50,95])
        rows.append(dict(event=name,place=pl,km=round(dd/1000,1),reported_min=ob,reported_low=l,reported_high=u,model_5=q5,model_median=q50,model_95=q95,ratio=q50/ob,overlaps_90=bool(q5<=u and q95>=l),median_in_reported=bool(l<=q50<=u),flood_height_5_m=h5,flood_height_median_m=h50,flood_height_95_m=h95))
    keep[name]=(mid,d,g.bed[P])
T=pd.DataFrame(rows).round(2); T.to_csv(OUT+"/flownet_test_2026_arrivals.csv",index=False); print(T.drop(columns=["reported_low","reported_high"]).to_string())
a=T[(T.event.str.startswith("26"))&(T.place!="Timure")]; b=T[T.place=="Salleri"].iloc[0]
print("T2: inside",int(a.overlaps_90.sum()),"of",len(a),"; median ratio %.2f"%a.ratio.median(),"->","PASS" if a.overlaps_90.sum()>=5 and .7<=a.ratio.median()<=1.3 else "FAIL")
print("T3: Salleri overlaps",b.overlaps_90,"median inside",b.median_in_reported,"->","PASS" if b.overlaps_90 and b.median_in_reported else "FAIL")
