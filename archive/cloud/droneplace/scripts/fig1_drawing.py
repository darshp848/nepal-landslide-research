"""Figure 1: the unit, its three feet, and how it is placed. A drawing, not to scale."""
import os, numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch, Ellipse, FancyBboxPatch
try: exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read()); apply_figure_style(sizes=(11,10,9))
except Exception: check_figure=lambda *a,**k:None
R=os.environ.get("DP_ROOT",".")
INK="#222222"; ROCK="#B9AFA3"; SNOW="#EAF1F6"; ICE="#BFDDEA"; BOX="#F2A541"; BLUE="#1F5F8B"; GREY="#6B6B6B"
fig=plt.figure(figsize=(10,8.6)); gs=fig.add_gridspec(2,1,height_ratios=[1.25,1],hspace=.12)
a=fig.add_subplot(gs[0]); a.set_xlim(0,100); a.set_ylim(0,56); a.axis("off"); a.set_title("Placing it: the pilot flies by hand and lowers the unit on a line; nobody stands on the slope (not to scale)")
# dangerous slope right, stable side left
a.add_patch(Polygon([(52,3),(62,9),(74,20),(86,33),(97,44),(100,46),(100,0),(52,0)],fc=ROCK,ec=INK,lw=1)); a.add_patch(Polygon([(86,33),(97,44),(100,46),(100,49),(96,47),(85.5,35)],fc=SNOW,ec=GREY,lw=.6))
a.add_patch(Polygon([(0,30),(8,27),(16,21),(26,12),(38,4),(52,3),(52,0),(0,0)],fc="#D5CEC4",ec=INK,lw=1))
def unit(ax,x,y,ang=43,s=1):
    t=np.radians(ang); M=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]); b=np.array([(-1.6,0),(1.6,0),(1.2,1.4),(-1.2,1.4)])*s; ax.add_patch(Polygon(b@M.T+(x,y),fc=BOX,ec=INK,lw=.8,zorder=4))
U=[(66.5,13.2),(72.5,18.6),(78.5,24.9),(83,29.8),(90,37)]
for x,y in U: unit(a,x,y)
# relay
rx,ry=10,26
a.plot([rx,rx],[ry,ry+8],color=INK,lw=1.6); a.add_patch(Polygon([(rx-4.5,ry+1.2),(rx-1,ry+.2),(rx-1,ry+3.6),(rx-4.5,ry+4.6)],fc=BLUE,ec=INK,lw=.7)); a.add_patch(Rectangle((rx+.8,ry-2.0),3.8,2.6,fc="#DDDDDD",ec=INK,lw=.7)); a.plot([rx-1.6,rx+1.6],[ry+8,ry+8],color=INK,lw=2.4)
for x,y in U: a.plot([rx+.3,x],[ry+7,y+1.6],color=BLUE,lw=.7,ls=(0,(4,3)),zorder=1)
a.text(14,44,"Relay on firm ground, 2 to 4 km\naway: two reference antennas,\nshake sensor, battery, panel",va="center"); a.annotate("",(rx+2.2,ry+8.6),(15.5,39.6),arrowprops=dict(arrowstyle="-",color=GREY,lw=.7))
a.text(37,17,"short-range radio",color=BLUE,ha="center",va="center"); a.annotate("",(39,24.2),(38,18.8),arrowprops=dict(arrowstyle="-",color=BLUE,lw=.6))
a.annotate("",(5,53),(rx-1.2,ry+8.8),arrowprops=dict(arrowstyle="->",color=BLUE,lw=1.2)); a.text(7,53,"to mobile network or satellite",va="center",color=BLUE)
# drone
dx,dy=72,48; a.plot([dx-5,dx+5],[dy,dy],color=INK,lw=2); a.add_patch(Rectangle((dx-1.6,dy-1.2),3.2,2,fc=INK));
for q in (-5,5): a.add_patch(Ellipse((dx+q,dy+1.3),6.4,.9,fc="#999999",ec=INK,lw=.5)); a.plot([dx+q]*2,[dy,dy+1.3],color=INK,lw=1)
a.plot([dx,72.5],[dy-1.2,21.0],color=INK,lw=.8); a.text(64.5,45,"line of 40 m or\nmore keeps rotor\nwind off the slope",ha="right",va="center"); a.annotate("",(71.9,43),(65.2,44.5),arrowprops=dict(arrowstyle="-",color=GREY,lw=.7))
a.text(72,53.2,"heavy or medium drone",ha="center",va="center")
a.text(80.5,8,"dangerous slope: 5 units,\n30 to 100 m apart",ha="center",va="center")
a.text(2,12,"stable side\nof the valley",ha="left",va="center")
# unit cut-aways
b=fig.add_subplot(gs[1]); b.set_xlim(0,100); b.set_ylim(0,44); b.axis("off"); b.set_title("The unit: one low box (25 x 25 x 12 cm), a different foot for each ground")
def box(x0,w=22,y0=17,h=10,inside=False):
    b.add_patch(FancyBboxPatch((x0,y0),w,h,boxstyle="round,pad=0,rounding_size=1.6",fc=BOX if not inside else "#FBE3BF",ec=INK,lw=1.1,zorder=3)); b.add_patch(Rectangle((x0+3,y0+h),9,.9,fc="#777777",ec=INK,lw=.6,zorder=3)); b.add_patch(Circle((x0+w-2.5,y0+h+1.0),1.0,fc="none",ec=INK,lw=1.4,zorder=3))
box(3,w=25,inside=True)
for i in range(7): b.add_patch(Circle((6.2+i*2.6,19.8),1.15,fc="#8DA9BF",ec=INK,lw=.6,zorder=4))
b.add_patch(Rectangle((5,22.6),17,2.4,fc="#7FB685",ec=INK,lw=.6,zorder=4))
b.text(1,38.5,"satellite antenna",va="center"); b.annotate("",(10,28.2),(9,37),arrowprops=dict(arrowstyle="-",color=GREY,lw=.7)); b.text(21,34,"eye for\nthe line",va="center"); b.annotate("",(25.4,29.2),(24.5,31.4),arrowprops=dict(arrowstyle="-",color=GREY,lw=.7))
b.text(1,8.5,"7 cold-proof battery cells;\nabove them position, tilt,\nshake and radio boards",va="center"); b.annotate("",(9,18.5),(9,12.8),arrowprops=dict(arrowstyle="-",color=GREY,lw=.7))
def ground(x0,x1,fc,y=11): b.add_patch(Rectangle((x0,2),x1-x0,y-2,fc=fc,ec=INK,lw=.8,zorder=1))
# rock: glue
box(34,w=18); ground(32,54,ROCK)
for x in (36,43,50): b.plot([x,x],[17,13],color=INK,lw=2,zorder=2); b.add_patch(Ellipse((x,12.1),4.4,2.2,fc="#5B5B5B",ec=INK,lw=.6,zorder=3))
b.text(43,38,"BARE ROCK\nthree glue pads",ha="center",va="center"); b.text(43,5.2,"1.56 kg",ha="center",va="center")
box(57,w=18); ground(55,77,ICE); b.plot([66,66],[17,4.5],color="#444444",lw=4.5,zorder=3)
for y in np.arange(5,11,1.2): b.plot([64.7,67.3],[y,y+.7],color=INK,lw=1,zorder=4)
for x in (58.5,73.5): b.plot([x,x-.0],[17,10.3],color=INK,lw=1.6,zorder=2)
b.text(66,38,"HARD ICE\nmotor-turned screw",ha="center",va="center"); b.text(72.3,6,"1.83 kg",ha="center",va="center")
box(80,w=16); ground(78,100,"#CFC6BA",y=7.5); b.add_patch(Ellipse((87,10.5),15,10,fc=ROCK,ec=INK,lw=1,zorder=2)); b.add_patch(Ellipse((87,10.5),15.6,3.6,fc="none",ec="#A3262A",lw=1.8,zorder=2.5))
[b.plot([x,xx],[17,yy],color="#A3262A",lw=1.8,zorder=2.6) for x,xx,yy in ((83,79.4,10.8),(93,94.6,10.8))]; b.text(88,38,"LOOSE ROCK\ncord round boulder",ha="center",va="center"); b.text(97.2,4.6,"1.56 kg",ha="right",va="center")
fig.savefig(f"{R}/figures/fig1_unit_and_placing.png",dpi=200); check_figure(fig,f"{R}/figures/fig1_unit_and_placing.png",final_width_in=10,min_pt=8)
plt.close(fig)
