"""Figure 2: simulated finds and false calls. Figure 3: holding at 35 degrees, and what each way out costs in battery."""
import os, numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
try: exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read()); apply_figure_style(sizes=(11,10,9))
except Exception: check_figure=lambda *a,**k:None
R=os.environ.get("DP_ROOT","."); T=lambda n:pd.read_csv(f"{R}/tables/{n}.csv")
s=T("sim_results").set_index("case").found_24h_or_false_per_year; x=T("sim_extra").set_index("case").found_24h_or_false_per_year
A=[("5 units, half lost, real loss rate goes on\n(this decides)",s.iloc[0],True),("Slope starts in the second month",s["reading: slope starts in days 31-60"],False),("No more losses after the first month",s["reading: no losses after the first month"],False),
   ("Same, and every guess at its best",x["best case for every guess, half lost, no later losses"],False),("No unit ever lost",s["no loss at all in 5 units"],False),
   ("10 units, half lost, refilled every 3 months",s["N=10, half lost, topped up every 90 days"],False),("10 units, half lost, refilled every month",s["N=10, half lost, topped up every 30 days"],False)]
B=[("Two units must agree\n(this decides)",s["PRIMARY W2b: false calls, no first-month loss"],True),("Tilt and snow signs ignored",s["tilt and snow flags ignored, false calls"],False),("Position noise twice as large",s["position noise doubled, false calls"],False),("One unit is enough",s["one agreeing unit is enough, false calls"],False),("Units sit on a glacier\n(weekly test off)",s["units on a glacier, false calls"],False)]
fig,(a,b)=plt.subplots(2,1,figsize=(9,7),gridspec_kw=dict(height_ratios=[7,5]),layout="constrained")
def dots(ax,L,f,off):
    for i,(n,v,main) in enumerate(L):
        y=len(L)-1-i; ax.plot([0,v],[y,y],color="#BBBBBB",lw=1.2,zorder=1); ax.scatter([v],[y],s=90 if main else 55,color="#B3401F" if main else "#4C6A85",marker="D" if main else "o",zorder=3); ax.text(v+off,y,f(v),va="center",fontsize=10,bbox=dict(fc="white",ec="none",pad=1),zorder=4)
    ax.set_yticks(range(len(L)-1,-1,-1),[n for n,_,_ in L]); ax.set_ylim(-.6,len(L)-.4); ax.tick_params(axis="y",length=0,labelsize=10)
dots(a,[(n,100*v,m) for n,v,m in A],lambda v:f"{v:.0f} %",2); a.set_xlim(0,104); a.set_xlabel("Runs in which a slope starting to move 5 cm a day is found within 24 h (%)")
a.axvspan(0,60,color="#F6E3DC",zorder=0); a.axvspan(90,104,color="#DCEBE0",zorder=0); a.text(30,len(A)-.25,"drop (under 60 %)",ha="center",va="bottom",fontsize=10); a.text(75,len(A)-.25,"undecided",ha="center",va="bottom",fontsize=10); a.text(97,len(A)-.25,"worth\nbuilding",ha="center",va="bottom",fontsize=10)
dots(b,B,lambda v:f"{v:.1f}",.15); b.set_xlim(0,8.2); b.set_xlabel("False “slope is moving” calls per cluster and year"); b.axvspan(5,8.2,color="#F6E3DC",zorder=0); b.axvspan(0,1,color="#DCEBE0",zorder=0)
b.text(.5,len(B)-.25,"pass (at most 1)",ha="center",va="bottom",fontsize=10); b.text(6.6,len(B)-.25,"drop (over 5)",ha="center",va="bottom",fontsize=10)
fig.savefig(f"{R}/figures/fig2_slope_or_sensor.png",dpi=200); check_figure(fig,f"{R}/figures/fig2_slope_or_sensor.png",final_width_in=9,min_pt=8); plt.close(fig)
h=T("holding"); h=h[h.slope_deg==35]; S=["bare rock","loose rock","hard ice","snow"]; M=["weighted bag","wide feet","spikes","harpoon or dart","expanding foam","line round a boulder","adhesive pads","motor-turned ice screw"]
P=h.pivot(index="method",columns="surface",values="SF_low").loc[M,S]
fig,(a,b)=plt.subplots(1,2,figsize=(12.6,5.6),gridspec_kw=dict(width_ratios=[1,1.05]),layout="constrained")
cm=ListedColormap(["#F6E3DC","#F7F1D5","#BFDCC6"]); a.imshow(P.values,cmap=cm,norm=BoundaryNorm([-1,1,2,99],3),aspect="auto")
for i in range(len(M)):
    for j in range(4):
        v=P.values[i,j]; a.text(j,i,("0" if v==0 else f"{v:.2f}" if v<1.995 else f"{v:.1f}")+(" *" if S[j]=="snow" and v>.5 else ""),ha="center",va="center",fontsize=11)
a.set_xticks(range(4),[c.capitalize() for c in S]); a.set_yticks(range(len(M)),[m.capitalize() for m in M]); a.tick_params(length=0,labelsize=10); a.set_xticks(np.arange(-.5,4),minor=True); a.set_yticks(np.arange(-.5,len(M)),minor=True); a.grid(which="minor",color="white",lw=2); a.tick_params(which="minor",length=0)
for sp in a.spines.values(): sp.set_visible(False)
a.set_title("Holding at 35 degrees: only glue on clean rock and a\nscrew in ice reach a safety factor of 2 (low estimates)"); a.set_xlabel("Safety factor in storm wind and, except in the snow column,\nunder 1 m of creeping snow.  * the snow itself slides")
k=T("link_power").set_index("option"); k.loc["Starlink 25 W"]=k.loc["Starlink Mini, always on"]; q=(25*24+12)/k.loc["Starlink Mini, always on","with_relay_Wh_day"]
for c in ("battery_kg","panel_W"): k[c]=k[c].astype(float); k.loc["Starlink 25 W",c]*=q  # same formula, scaled by energy a day
O=[("OneWeb terminal, always on","OneWeb, always on"),("Starlink Mini, always on, top of range","Starlink Mini, always on, 40 W"),("Starlink 25 W","Starlink Mini, always on, 25 W"),("Starlink Mini, 4 times a day","Starlink Mini, 4 times a day"),("Iridium IMT (9704), photo an hour at 2 kbit/s","Iridium, photo an hour"),("Starlink Mini, once a day (10 min start at 60 W in cold + 5 min at 40 W)","Starlink Mini, once a day"),("Starlink Mini, only on alarm (1 alarm + 1 weekly test in the week)","Starlink Mini, only on alarm"),("Mobile network, photo an hour","Mobile network, photo an hour"),("Fixed satellite, small messages (ST 6100 class)","Fixed satellite, a few bytes"),("Iridium 9603, 8 messages a day","Iridium, a few bytes")]
for i,(o,n) in enumerate(O):
    y=len(O)-1-i; v=k.loc[o]; b.plot([.6,v.battery_kg],[y,y],color="#CCCCCC",lw=1,zorder=1); b.scatter(v.battery_kg,y,s=60,color="#4C6A85",zorder=3); b.text(v.battery_kg*1.18,y,f"{v.battery_kg:.0f} kg, {v.panel_W:.0f} W panel" if v.battery_kg>=10 else f"{v.battery_kg:.1f} kg, {v.panel_W:.0f} W",va="center",fontsize=10)
b.set_xscale("log"); b.set_xlim(.8,4000); b.set_xticks([1,10,100,1000],["1","10","100","1000"]); b.set_yticks(range(len(O)-1,-1,-1),[n for _,n in O]); b.tick_params(axis="y",length=0,labelsize=10); b.set_ylim(-.6,len(O)-.4)
b.set_xlabel("Battery for the relay, 7 days without sun at −20 °C (kg)"); b.set_title("Way out from the relay: a dish left on needs 70 kg\nof battery or more, a dish used once a day 3 kg")
fig.savefig(f"{R}/figures/fig3_holding_and_links.png",dpi=200); check_figure(fig,f"{R}/figures/fig3_holding_and_links.png",final_width_in=12.6,min_pt=8); plt.close(fig)
