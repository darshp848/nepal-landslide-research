
"""Step 10b. Gain against number of sensors; travel-time check; who can walk out."""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT=os.environ["FN_OUT"]; VN={"A":"Bhote Koshi / Trishuli","B":"Budhi Gandaki"}
STY={"chosen":("#111111","-","o","stream posts, chosen by the method"),"R2 evenly spaced":("#2F6DB5","--","s","evenly spaced on the main river"),"R4 side-valley mouths":("#B45309","-.","D","mouths of the side valleys"),"R1 largest towns":("#7A3E9D",":","v","largest towns"),"R3 border first":("#6B7280",(0,(1,1)),"X","border first")}
fig,axs=plt.subplots(2,2,figsize=(10.5,8.2),sharex=True,sharey=True)
so=pd.read_csv(OUT+"/flownet_seismic_options.csv")
for j,v in enumerate("AB"):
    a=pd.read_csv(f"{OUT}/flownet_curve_{v}.csv"); pf=a["perfect alarm at 1 min"][0]; n=pd.read_csv(f"{OUT}/flownet_near_curve_{v}.csv")
    for i,(d,ch,sc,pp) in enumerate(((a,"greedy",100/pf,"all people"),(n,"chosen_for_near",1.,"near people (60 min)"))):
        ax=axs[i,j]; ax.grid(axis="y",color="#E5E7EB",lw=.7,zorder=0)
        for k,(c,ls,mk,lb) in STY.items(): ax.plot(d.sensors,d[ch if k=="chosen" else k]*sc,color=c,ls=ls,marker=mk,ms=4.5 if k!="chosen" else 5.5,lw=2.4 if k=="chosen" else 1.5,label=lb,zorder=4 if k=="chosen" else 3)
        q=so[(so.valley==v)&(so.people==pp)]; s=q[q.option=="seismic stations in the valley, 3 min, range x1"]; l=q[q.option=="seismic stations in the valley, 3 min, range x0.5"]; r=q[q.option=="seismic stations at random river sites (median of 200), range x1"]
        ax.fill_between(s.sensors,l.pct_of_perfect,s.pct_of_perfect,color="#15803D",alpha=.18,lw=0); ax.plot(s.sensors,s.pct_of_perfect,color="#15803D",marker="^",ms=8,lw=1.8,label="seismic stations in the valley (shade: half the range)",zorder=5); ax.plot(r.sensors,r.pct_of_perfect,color="#15803D",marker="^",mfc="white",ms=7,lw=1,ls=":",label="seismic stations at random river sites",zorder=5)
        ax.set_ylim(-3,103); ax.set_xlim(.3,20.7); ax.set_xticks([1,3,5,10,15,20]); ax.set_title(f"{VN[v]}: "+("all people" if i==0 else "people reached within 60 min"),loc="left",fontsize=11)
        if j==0: ax.set_ylabel("people-minutes, % of a perfect alarm")
        if i==1: ax.set_xlabel("number of sensors")
h,l=axs[0,0].get_legend_handles_labels(); fig.legend(h,l,loc="lower center",ncols=2,frameon=False,fontsize=10,bbox_to_anchor=(.5,0)); fig.subplots_adjust(left=.075,right=.985,top=.955,bottom=.235,hspace=.2,wspace=.06)

fig.savefig(OUT+"/flownet_curves.png",dpi=150)

import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT=os.environ["FN_OUT"]; c=pd.read_csv(OUT+"/flownet_calibration.csv"); c=c[c.kind=="arrival, min"]; t=pd.read_csv(OUT+"/flownet_test_2026_arrivals.csv")
fig,ax=plt.subplots(figsize=(7.4,6.2)); r=np.array([1.5,1000]); ax.fill_between(r,r/1.5,r*1.5,color="#E5E7EB",lw=0,zorder=0,label="within a factor of 1.5"); ax.plot(r,r,color="#6B7280",lw=1,zorder=1)
ax.scatter(c.observed,c.left_out,marker="o",s=48,facecolor="white",edgecolor="#2F6DB5",lw=1.6,zorder=4,label="fit events 2012-2023, each predicted without itself")
for e,(col,mk,lb) in {"26":("#C81E1E","s","26 Aug 2026 (not used for the fit)"),"11":("#B45309","D","11 Oct 2026 (not used for the fit)")}.items():
    q=t[t.event.str.startswith(e)]; ax.errorbar(q.reported_min,q.model_median,yerr=[q.model_median-q.model_5,q.model_95-q.model_median],xerr=[q.reported_min-q.reported_low,q.reported_high-q.reported_min],fmt=mk,color=col,ms=7,lw=1.2,capsize=2.5,zorder=5,label=lb)
off={"Gyirong port / Rasuwagadhi":(1.35,.62,"border port"),"Syabrubesi":(1.25,.72,"Syabrubesi"),"Betrawati":(1.15,.62,"Betrawati"),"Devghat":(.30,1.25,"Devghat"),"Salleri":(.42,1.5,"Salleri")}
for _,q in t.iterrows():
    if q.place in off: a,b,n=off[q.place]; ax.annotate(n,(q.reported_min,q.model_median),(q.reported_min*a,q.model_median*b),fontsize=10,arrowprops=dict(arrowstyle="-",lw=.5,color="#555"))
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(1.7,900); ax.set_ylim(1.7,900); k=[2,5,10,20,50,100,200,500]; ax.set_xticks(k,k); ax.set_yticks(k,k); ax.minorticks_off()
ax.set_xlabel("reported arrival, minutes after the collapse"); ax.set_ylabel("modelled arrival, minutes (bar: 5-95%)"); ax.legend(loc="upper left",frameon=False,fontsize=10); ax.set_title("The frozen travel-time model was about a quarter slow in August\nand more than twice too slow at Salleri in October",loc="left",fontsize=11); fig.tight_layout()

fig.savefig(OUT+"/flownet_travel_time.png",dpi=150)
