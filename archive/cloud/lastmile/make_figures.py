"""Draws both figures from lastmile_results.csv and the arrival ranges in lastmile_places.csv."""
import pathlib, pandas as pd, matplotlib.pyplot as plt
H=pathlib.Path(__file__).resolve().parent if "__file__" in globals() else pathlib.Path(".")
RED,BLUE,GREY="#B5482F","#2F6B9A","#6B7785"
if "apply_figure_style" not in globals():
    plt.rcParams.update({"font.size":9,"axes.titlesize":10,"axes.labelsize":10,"axes.spines.top":False,"axes.spines.right":False,"legend.frameon":False,"savefig.dpi":400,"savefig.bbox":"tight","axes.titlelocation":"left"})
rows=[("Border crossing and dry port",6,9,"466 foreigners missing in Rasuwa"),("Timure",8,16,"673 residents of the two\nupper municipalities"),("Syabrubesi",13,23,""),
      ("Mailung and\nUpper Trishuli works",20,35,"802 residents of the two\nlower municipalities;\nworkers not separable"),("Khalde",35,45,""),("Betrawati",43,53,"657\u2013813 residents\nof Nuwakot"),("Trishuli Bazaar and Bidur",43,77,""),
      ("Devighat",83,93,"no count published"),("Galchhi",103,113,"no missing residents listed"),("Malekhu",169,193,"no missing residents listed"),("Devghat",353,403,"no missing residents listed")]
def fig1():
    fig,ax=plt.subplots(figsize=(7.0,4.8))
    for i,(n,a,b,t) in enumerate(rows):
        ax.plot([a,b],[i,i],lw=7,solid_capstyle="butt",color=RED if a<38 else BLUE,zorder=3)
        if t: ax.text(560,i+(.5 if "\n" in t else 0),t,va="center",ha="left",fontsize=8)
    ax.axvline(38.5,ymax=.93,color="#222222",lw=1.2,ls="--",zorder=1); ax.axvline(1,ymax=.93,color="#777777",lw=1.2,ls=":",zorder=1)
    ax.set_xscale("log"); ax.set_xlim(.8,520); ax.set_ylim(len(rows)-.4,-1.35)
    ax.text(.85,-1.0,"1-minute alarm",ha="left",va="center",fontsize=8); ax.text(38.5,-1.0,"first text message, 38 min",ha="center",va="center",fontsize=8)
    ax.text(560,-1.0,"Dead or missing, by record",ha="left",va="center",fontsize=8,fontweight="bold")
    ax.set_xticks([1,2,5,10,20,50,100,200,400]); ax.set_xticklabels(["1","2","5","10","20","50","100","200","400"]); ax.minorticks_off()
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.set_xlabel("Flood arrival, minutes after the 08:37 collapse (log scale)")
    ax.plot([],[],lw=7,color=RED,label="water before or with\nthe message"); ax.plot([],[],lw=7,color=BLUE,label="water after the message")
    ax.legend(loc="lower left",fontsize=8,bbox_to_anchor=(.02,.12)); fig.subplots_adjust(left=.24,right=.70); return fig
def fig2():
    T=pd.read_csv(H/"lastmile_results.csv").set_index("option"); fig,(a1,a2)=plt.subplots(1,2,figsize=(6.6,3.5),gridspec_kw=dict(wspace=.8))
    A=[("alarm at 1 minute","Alarm at 1 minute"),("phone tree","Phone tree"),("drills","Drills"),("cell broadcast","Cell broadcast"),("sirens","Sirens"),("local language and place","Local language\nand place")]
    for i,(k,l) in enumerate(A):
        r=T.loc[k]; c=GREY if i else RED; a1.plot([r.lo,r.hi],[i,i],color=c,lw=2.2); a1.plot(r["median"],i,"o",color=c,ms=6)
        a1.text(20,i,f"{r['first']:.0f} %" if r["first"]>=.5 else "<1 %",va="center",ha="right",fontsize=8)
    a1.set_yticks(range(6)); a1.set_yticklabels([l for _,l in A]); a1.set_ylim(5.6,-1.1); a1.set_xlim(-.4,20.5); a1.set_xticks([0,5,10,15])
    a1.text(20,-.8,"ranks first",ha="right",va="center",fontsize=8,fontweight="bold"); a1.set_title("One change to the real day")
    B=[("alarm at 1 minute","Alarm alone"),("alarm + local language and place","+ language and place"),("alarm + phone tree","+ phone tree"),("alarm + sirens","+ sirens"),("alarm + drills","+ drills"),("alarm + cell broadcast","+ cell broadcast"),("all six","All six")]
    for i,(k,l) in enumerate(B):
        r=T.loc[k]; c=BLUE if i else RED; a2.plot([r.lo,r.hi],[i,i],color=c,lw=2.2); a2.plot(r["median"],i,"s" if i else "o",color=c,ms=6)
    a2.set_yticks(range(7)); a2.set_yticklabels([l for _,l in B]); a2.set_ylim(6.6,-1.1); a2.set_xlim(-1,60); a2.set_xticks([0,20,40,60]); a2.set_title("1-minute alarm plus others")
    for a,s,x in ((a1,"a",-.75),(a2,"b",-.7)):
        a.set_xlabel("Deaths avoided, %\n(median, 90 % range)"); a.text(x,1.03,s,transform=a.transAxes,fontweight="bold",fontsize=11)
    return fig
if __name__=="__main__" and "submit_cell" not in globals():
    fig1().savefig(H/"fig1_places.png"); fig2().savefig(H/"fig2_options.png")
