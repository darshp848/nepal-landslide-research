
"""Step 10a. Map of both valleys with the chosen river reaches."""
import os, sys, numpy as np, pandas as pd, pickle, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D; from matplotlib.colors import LightSource
C=os.environ["FN_CACHE"]; OUT=os.environ["FN_OUT"]; import rasterio; from pyproj import Transformer
g=np.load(C+"/grid.npz"); z=g["z"]; T=rasterio.Affine(*g["T"]); hh,ww=z.shape; to=Transformer.from_crs(4326,32645,always_xy=True)
k=10; zz=z[::k,::k]; ls=LightSource(315,45); shade=ls.hillshade(np.nan_to_num(zz,nan=0),vert_exag=1.5,dx=300,dy=300)

import shapely, pyarrow.parquet as pq
gb=shapely.from_wkb(pq.read_table(os.path.join(os.environ["FN_CACHE"],"..","data","ov_country_NP.parquet")).to_pandas().geometry.values[0]); NPB=[]
for p in (gb.geoms if hasattr(gb,"geoms") else [gb]):
    c=np.array(p.exterior.coords); c=c[(c[:,0]>84)&(c[:,0]<86.4)&(c[:,1]>28)]
    if len(c)>5: X,Y=to.transform(c[:,0],c[:,1]); a,b=~T*(X,Y); NPB.append(np.column_stack([a,b])*.03)
def px(lo,la): a,b=~T*to.transform(lo,la); return np.array(a)*.03,np.array(b)*.03   # km from the top left corner
gy,gx=np.gradient(z,30.); sl=np.degrees(np.arctan(np.hypot(gx,gy))); src=(sl>=35)&(z>=4000)
S=pd.read_csv(OUT+"/flownet_sites.csv"); SQ=pd.read_csv(OUT+"/flownet_seismic_sites.csv"); si={v:pickle.load(open(f"{C}/site_{v}.pkl","rb")) for v in "AB"}
rep,acc,dn=g["rep"],g["acc"],g["dn"]; ry,rx=rep//ww*.03,rep%ww*.03; a2=acc[rep]*9e-4
pop30=np.bincount(g["cn"][(g["cn"]>=0)&(g["hand"]<30)],weights=g["pop"].ravel()[(g["cn"]>=0)&(g["hand"]<30)],minlength=dn.size)
fig,axs=plt.subplots(1,2,figsize=(13.5,8.3),gridspec_kw=dict(wspace=.05,width_ratios=[1.02,1]))
ext=dict(A=(26,160,2,154),B=(8,100,30,158)); PL=dict(A={"Rasuwagadhi\n(border)":(85.3785,28.2772,-33,-8),"Syabrubesi":(85.345,28.162,-22,-3),"Betrawati":(85.185,27.972,-20,-4),"Galchhi":(85.003,27.796,3,5)},B={"Salleri":(84.886,28.362,-13,3),"Arughat":(84.811,28.047,-15,0),"Samagaun":(84.640,28.590,-8,-3),"Benighat":(84.785,27.81,5,3)})
EV=dict(A=(85.527,28.288,"26 Aug 2026\ncollapse"),B=(84.9345,28.5336,"11 Oct 2026\ncollapse"))
for ax,v,ti in zip(axs,"AB",("Bhote Koshi / Trishuli","Budhi Gandaki")):
    u=(g["uA"] if v=="A" else g["uB"]).reshape(hh,ww)[::k,::k]>0
    ax.imshow(shade,cmap="gray",vmin=-.6,vmax=1.25,extent=(0,ww*.03,hh*.03,0),alpha=.75); veil=np.ones(u.shape+(4,)); veil[...,3]=np.where(u,0,.62); ax.imshow(veil,extent=(0,ww*.03,hh*.03,0))
    d=(src[:hh//k*k,:ww//k*k].reshape(hh//k,k,ww//k,k).mean((1,3))>.25)&u[:hh//k,:ww//k]; m=np.zeros(d.shape+(4,)); m[...,:3]=(.80,.47,.20); m[...,3]=np.where(d,.55,0); ax.imshow(m,extent=(0,ww//k*k*.03,hh//k*k*.03,0))
    used=si[v]["hit"]>0; st=np.flatnonzero(used&(a2>60)&(dn>=0)); 
    for n in st: ax.plot([rx[n],rx[dn[n]]],[ry[n],ry[dn[n]]],color="#2F6DB5",lw=.5+1.6*min(a2[n]/4000,1),zorder=3)
    q=np.flatnonzero(used&(pop30>40)); ax.scatter(rx[q],ry[q],s=pop30[q]/9,color="#7A3E9D",alpha=.45,lw=0,zorder=4)
    for lab,mk,fc,ec,off in (("main score","o","#111111","white",(0,0)),("near people (within 60 min)","s","#FFD21F","black",(0,0))):
        t=S[(S.valley==ti)&(S["list"]==lab)&(S.order<=5)]
        for _,r in t.iterrows():
            n=si[v]["cand"][si[v]["S" if lab=="main score" else "Sn"][int(r.order)-1]]; dx=-1.7 if mk=="o" else 1.7
            ax.scatter(rx[n]+dx,ry[n],marker=mk,s=135,color=fc,edgecolor=ec,lw=.9,zorder=7); ax.text(rx[n]+dx,ry[n]+.05,int(r.order),ha="center",va="center",fontsize=9,color="white" if mk=="o" else "black",zorder=8)
    qs=SQ[(SQ.valley==v)&(SQ.people=="all people")&(SQ.range_factor==1)&(SQ.order<=2)]
    for _,r in qs.iterrows():
        x,y=px(r.lon,r.lat); ax.scatter(x,y,marker="^",s=170,color="#15803D",edgecolor="white",lw=1,zorder=7)
    for nm,(lo,la,ox,oy) in PL[v].items():
        x,y=px(lo,la); ax.annotate(nm,(x,y),(x+ox,y+oy),fontsize=10,zorder=9,arrowprops=dict(arrowstyle="-",lw=.6,color="#333"),bbox=dict(fc="white",ec="none",alpha=.75,pad=1))
    x,y=px(*EV[v][:2]); ax.scatter(x,y,marker="*",s=230,color="#C81E1E",edgecolor="white",zorder=8); ax.annotate(EV[v][2],(x,y),(x+5,y-7) if v=="A" else (x+7,y+1),fontsize=10,color="#A01515",zorder=9,bbox=dict(fc="white",ec="none",alpha=.75,pad=1))
    x0,x1,y0,y1=ext[v]; ax.set_xlim(x0,x1); ax.set_ylim(y1,y0); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(ti,loc="left",fontsize=12)
    ax.plot([x0+5,x0+25],[y0+8]*2,color="k",lw=2.5); ax.text(x0+15,y0+7,"20 km",ha="center",va="bottom",fontsize=10)
    if NPB is not None:
        for xy_ in NPB: ax.plot(xy_[:,0],xy_[:,1],color="#444",lw=1.1,ls=(0,(6,3)),zorder=5)
h=[Line2D([],[],marker="o",ls="",mfc="#111",mec="white",ms=11,label="best 5 posts, all people"),Line2D([],[],marker="s",ls="",mfc="#FFD21F",mec="k",ms=11,label="best 5 posts, people reached within 60 min"),Line2D([],[],marker="^",ls="",mfc="#15803D",mec="white",ms=13,label="best 2 seismic stations inside the valley"),Line2D([],[],marker="s",ls="",mfc=(.80,.47,.20,.55),mec="none",ms=11,label="sampled start area (steep, above 4000 m)"),Line2D([],[],marker="o",ls="",mfc="#7A3E9D",mec="none",alpha=.5,ms=10,label="people below 30 m above the river (disc of this size: 700)"),Line2D([],[],color="#444",ls=(0,(6,3)),label="Nepal-China border"),Line2D([],[],marker="*",ls="",mfc="#C81E1E",mec="white",ms=15,label="2026 collapse, not used for siting")]
h[4].set_markersize(np.sqrt(700/9)); fig.legend(handles=h,loc="lower center",ncols=3,columnspacing=1.6,frameon=False,fontsize=10,bbox_to_anchor=(.5,.0)); fig.subplots_adjust(left=.01,right=.99,top=.96,bottom=.115)

fig.savefig(OUT+"/flownet_map.png",dpi=130)
