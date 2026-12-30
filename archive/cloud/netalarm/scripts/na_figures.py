import os
try:  # load Claude Science's figure helpers
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
import numpy as np, pandas as pd, matplotlib.pyplot as plt, json
from scipy.stats import beta
apply_figure_style(sizes=(9,8,7))
HIT,MISS,INK='#1f5fbf','#c4581a','#444444'
c=pd.read_csv('netalarm/netalarm_cases.csv'); u=c[c.usable>=3].copy(); u['a']=u.a_caught.astype(bool); J=json.load(open('netalarm/rates.json')); S=json.load(open('netalarm/spacing.json'))
def cp(k,n): return (0 if k==0 else 100*beta.ppf(.025,k,n-k+1), 100 if k==n else 100*beta.ppf(.975,k+1,n-k))
# ---------- figure 1
fig,ax=plt.subplots(1,2,figsize=(6.9,3.3),sharex=True,sharey=True,layout='constrained')
for i,(d,t) in enumerate(((u[u.set=='new'],'New collapses'),(u[u.set!='new'],'Collapses its makers had used'))):
    a=ax[i]; a.fill_between([15,340],10,500,color='#e9eef6',lw=0,zorder=0); h=d.a; b=d.volume_Mm3>=10
    a.plot(d.third_km[~h],d.volume_Mm3[~h],'x',color=MISS,ms=5,mew=1.3,label='missed',zorder=2); a.plot(d.third_km[h],d.volume_Mm3[h],'o',color=HIT,ms=6,mec='white',mew=.5,label='caught within 5 min',zorder=3)
    a.set(xscale='log',yscale='log',xlim=(15,340),ylim=(3.8,500)); a.set_xticks([20,50,100,200,300],['20','50','100','200','300']); a.set_yticks([5,10,20,50,100,300],['5','10','20','50','100','300']); a.minorticks_off()
    a.set_title(f'{t}:\n{int((h&b).sum())} of {int(b.sum())} caught in the shaded group'); a.set_xlabel('Distance to the third-nearest station (km)'); panel_letter(a,'ab'[i],dx=-.08 if i else -.17)
ax[0].set_ylabel('Volume (million m³)'); fig.legend(*ax[0].get_legend_handles_labels(),loc='outside lower center',ncols=2)
# Shows: netalarm_fig1.png: Collapses caught or missed by station agreement: two scatter panels, distance to third station across, volume up, new and used collapses. Of 10 million m3 or more, 6 of 17 new and 13 of 15 used ones were caught.
# Methods: netalarm_fig1.png
# 1. One point per collapse with three or more usable open stations within 300 km; up to the eight nearest, at least 8 km apart.
# 2. The unchanged software (rule v1) saw the records as if live; the centre of its watched region was moved at random.
# 3. Caught: level 1 from 60 s before to 300 s after the published time, with a start within 120 s of it.
# 4. Left: collapses that neither tuned nor tested the software. Right: its development and earlier test events.
# 5. Shaded: 10 million cubic metres or more, the size the pass mark applies to.
fig.savefig('netalarm/netalarm_fig1.png'); check_figure(fig,'netalarm/netalarm_fig1.png',final_width_in=7.2,min_pt=7); plt.close(fig)
# ---------- figure 2
fig,a=plt.subplots(figsize=(5.6,3.8),layout='constrained')
a.fill_between([50,100],.3,12,color='#dcefe0',lw=0,zorder=0); a.fill_between([0,30],.3,150,color='#f3e3d8',lw=0,zorder=0); a.fill_between([30,100],50,150,color='#f3e3d8',lw=0,zorder=0)
a.text(98,.36,'pass',color='#2c6b3a',fontsize=8,ha='right'); a.text(2,.36,'drop',color='#8a4413',fontsize=8); a.text(32,.36,'undecided',color=INK,fontsize=8)
M=J['main']; q=J['quiet']['8']; b=J['quiet']['3']; n,f,fn,ff=S['main']['near'],S['main']['far'],S['false_near']['raw'],S['false_far']['raw']
P=[('o',HIT,'All networks, up to 8 stations',(M['a']['pct'],M['a']['lo'],M['a']['hi']),(q['raw']['per_year'],q['raw']['lo'],q['raw']['hi']),(7,-13)),
   ('s','#6a51a3','The same, after the earthquake list',(M['a']['pct'],M['a']['lo'],M['a']['hi']),(q['after_M55']['per_year'],q['after_M55']['lo'],q['after_M55']['hi']),(7,-13)),
   ('v','#6b6b6b','Nearest 3 stations only',(M['b']['pct'],M['b']['lo'],M['b']['hi']),(b['raw']['per_year'],b['raw']['lo'],b['raw']['hi']),(7,-13)),
   ('D','#0b7a75','Third station within 100 km',(100*n[0]/n[1],n[2],n[3]),(fn[1],fn[2],fn[3]),(-128,10))]
for mk,col,l,x,y,o in P:
    a.plot(x[1:],[y[0]]*2,color=col,lw=1.6); a.plot([x[0]]*2,y[1:],color=col,lw=1.6); a.plot(x[0],y[0],mk,color=col,ms=7,mec='white',mew=.7,zorder=4); a.annotate(l,(x[0],y[0]),xytext=o,textcoords='offset points',fontsize=8,color=col)
a.set(yscale='log',xlim=(0,100),ylim=(.3,150),xlabel='New collapses of 10 million m³ or more caught within 5 min (%)',ylabel='False alarms per network and year',title='Undecided with up to eight stations, drop with three'); a.set_yticks([.5,1,2,5,12,20,50,100],['0.5','1','2','5','12','20','50','100']); a.minorticks_off()
# Shows: netalarm_fig2.png: Station agreement against the pass marks: scatter, share caught across, false alarms per network and year up (log). Up to eight stations: 35 % and 25 a year, undecided. Third station within 100 km: 5 of 6 caught, 40 a year.
# Changed: the title, which had said that no version drops; data as before.
# Methods: netalarm_fig2.png
# 1. Across: share of new collapses of 10 million cubic metres or more caught; 17 in all, 6 of them with a third station within 100 km.
# 2. Up: level 1 on random days without a known collapse, divided by the time with three or more stations working.
# 3. Earthquake list: alarms from 90 s before to 60 min after the first wave of a listed quake of magnitude 5.5 or more are struck out.
# 4. Bars: exact 95 % intervals. Shading: the marks fixed before the test.
# 5. The split at 100 km was chosen after the results were seen.
fig.savefig('netalarm/netalarm_fig2.png'); check_figure(fig,'netalarm/netalarm_fig2.png',final_width_in=5.6,min_pt=7); plt.close(fig)
# ---------- figure 3
fig,ax=plt.subplots(1,2,figsize=(6.9,3.0),layout='constrained'); N=np.arange(3,9)
a=ax[0]; B=J['by_stations']['main']; k=[B[str(i)] for i in N]; lo,hi=np.array([cp(x,17) for x in k]).T; y=100*np.array(k)/17
a.errorbar(N,y,[y-lo,hi-y],fmt='o-',color=HIT,ms=6,lw=1.3,capsize=2.5); a.axhline(50,color=INK,lw=.8,ls='--'); a.axhline(30,color=INK,lw=.8,ls=':'); a.text(4.5,51.2,'pass',fontsize=7,color=INK,ha='center'); a.text(4.5,31.2,'drop',fontsize=7,color=INK,ha='center')
for i,x,h in zip(N,k,hi): a.annotate(f'{x} of 17',(i,h),xytext=(0,3),textcoords='offset points',ha='center',fontsize=7)
a.set(xlabel='Nearest stations used (at most)',ylabel='New large collapses caught (%)',ylim=(0,78),xlim=(2.6,8.5),title='Below six stations it catches little'); a.set_xticks(N); panel_letter(a,'a',dx=-.17)
a=ax[1]
for key,col,mk,l,dx in (('raw',MISS,'s','as raised',-.09),('after_M55','#6a51a3','o','after the earthquake list',.09)):
    r=[J['quiet'][str(i)][key] for i in N]; y=np.array([x['per_year'] for x in r]); a.errorbar(N+dx,y,[y-[x['lo'] for x in r],[x['hi'] for x in r]-y],fmt=mk+'-',color=col,ms=5.5,lw=1.3,capsize=2.5,label=l)
a.axhline(12,color=INK,lw=.8,ls='--'); a.text(7.55,12.5,'pass',fontsize=7,color=INK,ha='center')
a.set(xlabel='Nearest stations used (at most)',ylabel='False alarms per network and year',ylim=(0,48),xlim=(2.6,8.5),title='More stations also ring more often'); a.set_xticks(N); a.legend(loc='upper left'); panel_letter(a,'b',dx=-.17)
# Shows: netalarm_fig3.png: Effect of the number of stations: two line panels, stations used across. Caught rises from 2 of 17 with three stations to 6 of 17 with six or more; false alarms rise from 4 to 25 per network and year.
# Changed: the labels of the marks moved off the error bars; data as before.
# Methods: netalarm_fig3.png
# 1. Each collapse and quiet day was run again with only the nearest three to eight stations of its network.
# 2. A network with fewer stations than the number shown keeps all it has.
# 3. Left: new collapses of 10 million cubic metres or more caught within 5 min. Right: level 1 on random days per year of working time.
# 4. Lines across: the marks fixed before the test. Bars: exact 95 % intervals. The same events and days are used at every number, so the points are not independent.
fig.savefig('netalarm/netalarm_fig3.png'); check_figure(fig,'netalarm/netalarm_fig3.png',final_width_in=7.2,min_pt=7); plt.close(fig)
