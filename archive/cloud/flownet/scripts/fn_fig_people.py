
"""Step 10c. Who can walk out, and how much time each place has."""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT=os.environ["FN_OUT"]; VN={"A":"Bhote Koshi / Trishuli","B":"Budhi Gandaki"}; w=pd.read_csv(OUT+"/flownet_who_gets_out.csv"); w=w[(w.people.str.startswith("near"))&(w.react_min==3)]; p=pd.read_csv(OUT+"/flownet_places.csv"); p=p[p.arrival_5.notna()&(p.people_below_30m>0)]
fig,axs=plt.subplots(2,2,figsize=(11.5,8.4),gridspec_kw=dict(height_ratios=[1,1.15],hspace=.42,wspace=.42))
order=["38 min, as in August 2026","10 chosen stream posts","2 valley seismic stations","2 seismic + 10 posts","perfect, 1 min"]; CO=(("walk_out_pct","#15803D","","can walk out"),("warned_too_late_pct","#F2C14E","//","warned, too late to walk out"),("no_warning_pct","#7F1D1D","","no warning before the flow"))
for ax,v in zip(axs[0],"AB"):
    q=w[w.valley==v].set_index("alarm").loc[order]; l=np.zeros(5); y=np.arange(5)[::-1]
    for c,co,ht,lb in CO:
        x=q[c].values; ax.barh(y,x,left=l,color=co,hatch=ht,edgecolor="white",lw=.6,label=lb,height=.68)
        if c=="walk_out_pct":
            for yy,xx in zip(y,x): ax.text(xx/2,yy,f"{xx:.0f}%",ha="center",va="center",color="white",fontsize=10)
        l=l+x
    ax.set_yticks(y,["38 min (August 2026)"]+order[1:]); ax.set_xlim(0,100); ax.set_xlabel("% of people reached within 60 min"); ax.set_title(VN[v],loc="left",fontsize=11)
h,l_=axs[0,0].get_legend_handles_labels(); fig.legend(h,l_,loc="upper center",ncols=3,frameon=False,fontsize=10,bbox_to_anchor=(.5,1.0))
for ax,v in zip(axs[1],"AB"):
    q=p[p.valley==v].reset_index(drop=True); y=np.arange(len(q))[::-1]; ax.axvspan(1,3,color="#E5E7EB",zorder=0); ax.grid(axis="x",color="#EEF0F3",lw=.7,zorder=0)
    ax.hlines(y,q.arrival_5,q.arrival_95,color="#2F6DB5",lw=3,alpha=.6,zorder=2); ax.scatter(q.arrival_median,y,color="#2F6DB5",s=42,zorder=3,label="flow arrives: median and 5-95% of collapses that reach it")
    need=6+q.walk_p90_min; ax.scatter(need,y,marker="|",s=190,color="#C81E1E",lw=2.4,zorder=4,label="perfect alarm + delivery + reaction + walk (slowest 10%)")
    ax.set_xscale("log"); ax.set_xlim(1.6,2600); k=[2,5,10,30,60,180,600,1800]; ax.set_xticks(k,k); ax.minorticks_off(); ax.set_yticks(y,q.place); ax.set_ylim(-.7,len(q)-.3); ax.set_xlabel("minutes after the collapse"); ax.set_title(VN[v]+": time at each place",loc="left",fontsize=11)
    for a in ax.collections: a.set_clip_on(True)
for a in axs[1]: 
    [x.remove() for x in list(a.patches)]
h,l_=axs[1,0].get_legend_handles_labels(); fig.legend(h,l_,loc="lower center",ncols=2,frameon=False,fontsize=10,bbox_to_anchor=(.5,-.01)); fig.subplots_adjust(left=.165,right=.985,top=.915,bottom=.115)

fig.savefig(OUT+"/flownet_people.png",dpi=140)
