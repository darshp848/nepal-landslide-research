import os
try:
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
import pandas as pd, numpy as np, pathlib, matplotlib.pyplot as plt
from scipy.stats import beta
B='./work/results/landform/'; T=B+'tables/'; apply_figure_style(sizes=(11,10,9)); BL='#2a78d6'; GR='#8a8a85'; OR='#c2571a'; INK='#333333'
a=pd.read_csv(T+'testA_cases.csv'); a=a[a.set==1]; d=pd.read_csv(T+'testA_decoys.csv'); s=pd.read_csv(T+'testA_summary.csv'); dc=pd.read_csv(T+'decoy_summary.csv')
fig,(p,q)=plt.subplots(1,2,figsize=(10.6,4.4),layout='constrained',width_ratios=[1,1.25]); b=np.linspace(0,1,11)
for v,c,ls,n in ((a.E40_rank,BL,'-',f'{len(a)} collapses'),(d.E40_rank,GR,'--',f'{len(d)} decoys (ordinary slopes)')):
    h=np.histogram(v,b)[0]/len(v)*100; p.stairs(h,b*100,color=c,ls=ls,lw=2.2,label=n)
p.axhline(10,color=INK,lw=.8,ls=':',label='pure luck'); p.set(xlabel='Share of its own like slopes that a slope beats (%)',ylabel='Share of slopes (%)',xlim=(0,100),ylim=(0,24)); p.legend(loc='upper left'); p.set_title('Collapsed slopes do not hold more rock\nabove the 40 degree surface')
rows=[('All collapses',s[(s.what=='all, fully matched')&(s.score=='E40')].iloc[0],BL),('  first failures',s[s.what=='first failures'].iloc[0],BL),('  repeat failures',s[s.what=='repeat failures'].iloc[0],BL),('  matched on rock and ice only',s[s.what.str.startswith('matched')].iloc[0],BL),('Valley cut (secondary)',s[(s.what=='all, fully matched')&(s.score=='cut')].iloc[0],BL),('Ice lowering at foot (secondary)',s[(s.what=='all, fully matched')&(s.score=='low')].iloc[0],BL)]
e=dc[dc.score=='E40'].iloc[0]; rows.append(('Decoys',dict(share=e.share,exact_lo=beta.ppf(.025,e.above,e.n-e.above+1),exact_hi=beta.ppf(.975,e.above+1,e.n-e.above),above=e.above,n=e.n),GR))
for i,(n,r,c) in enumerate(rows):
    y=len(rows)-1-i; q.plot([100*r['exact_lo'],100*r['exact_hi']],[y,y],color=c,lw=2); q.plot(100*r['share'],y,'s' if n=='Decoys' else 'o',color=c,ms=8); q.text(26.5,y,f"{int(r['above'])} of {int(r['n'])}",va='center',fontsize=10)
q.axvline(25,color=OR,lw=1.6); q.axvline(5.9,color=INK,lw=.8,ls=':'); q.set_yticks(range(len(rows)),[r[0] for r in rows][::-1]); q.set(xlim=(-.8,33),ylim=(-.6,len(rows)-.1),xlabel='Share standing out above 95 % of like slopes (%), exact 95 % interval'); q.text(24.5,len(rows)-.45,'needed: 25 %',ha='right',fontsize=10,color=OR); q.text(6.3,len(rows)-.45,'luck: 5.9 %',fontsize=10,color=INK); q.set_title('None comes near the pass mark')
# Shows: Test A: left, histogram of the share of like slopes beaten, 83 collapses and 200 decoys; right, share standing out with intervals. 2 of 83 collapses and 14 of 200 decoys stand out.
# Methods:
# 1. Rock above a 40 degree surface was computed from heights measured before each collapse, with published ice thickness taken off.
# 2. Each collapse, and each of 200 ordinary slopes run as if it had collapsed, was ranked among its own like slopes.
# 3. A slope stands out if at least 95 % of its like slopes lie strictly below it.
# 4. Intervals are exact binomial 95 % intervals; the dotted lines are what pure luck gives.
fig.savefig(B+'fig1_testA.png'); check_figure(fig,B+'fig1_testA.png',final_width_in=10.6,min_pt=8); plt.close(fig)

C=pd.read_csv(B+'frozen/cases_frozen.csv'); C=C[C.region!='HMA']; R_=[('used','Used in the test',BL,''),('repeat within 1 km of an earlier kept case','Repeat on the same slope',GR,'//'),('too few like slopes','Too few like slopes',INK,''),('missing: gaps in the earlier heights','Missing: gap in the earlier heights',OR,'xx'),('heights later than, or not surely before, the collapse','Missing: heights not surely older','#e3b49a','')]
N={'STE':'Saint Elias','GLBA':'Glacier Bay','CHU':'Chugach'}; fig,x=plt.subplots(figsize=(8.6,3.6),layout='constrained')
for i,r in enumerate(['CHU','GLBA','STE']):
    l=0
    for k,n,c,h in R_:
        v=((C.region==r)&(C.reason==k)).sum(); x.barh(i,v,left=l,color=c,hatch=h,edgecolor='white',lw=1.2,height=.62,label=n if r=='STE' else None)
        if v>=10: x.text(l+v/2,i,str(v),ha='center',va='center',fontsize=10,color='white' if k=='used' else 'black',bbox=None if k=='used' else dict(fc='white',ec='none',pad=1.2))
        l+=v
x.set_yticks(range(3),[N[r] for r in ['CHU','GLBA','STE']]); x.set(xlabel='Collapses in the survey',xlim=(0,228)); x.set_title('Most listed collapses have no height map that is surely older'); fig.legend(*x.get_legend_handles_labels(),loc='outside lower center',ncols=2)
# Shows: Fate of the 407 surveyed collapses: stacked bars, count across, three surveys. 83 are used; 267 have no surely older heights and 25 fall in gaps.
# Methods:
# 1. Each listed collapse was given the first reason that applied, in a fixed order: date, gap, repeat, too few like slopes.
# 2. Glacier Bay uses the shuttle map of February 2000; the two surveys north of 60 degrees use Copernicus heights measured before 17 January 2015.
fig.savefig(B+'fig2_lost.png'); check_figure(fig,B+'fig2_lost.png',final_width_in=8.6,min_pt=8); plt.close(fig)

t=pd.read_csv(T+'testB.csv'); fig,x=plt.subplots(figsize=(8,4),layout='constrained'); K=[(1,'(1) distance to earlier collapse','o',BL),(2,'(2) distance + rock above 40 degrees','D',OR),(3,'(3) old model, earlier heights','^',GR)]
for i,r in enumerate(['STE','GLBA','CHU']):
    for k,n,m,c in K:
        e=t[(t.judged_on==r)&(t.list==k)].iloc[0]; X=i+(k-2)*.22; x.plot([X,X],[100*e.exact_lo,100*e.exact_hi],color=c,lw=2); x.plot(X,100*e.share,m,color=c,ms=9,label=n if i==0 else None); x.text(X+.035,100*e.share+1.2,f'{int(e.inside)}',fontsize=10)
x.axhline(30,color=INK,lw=1.2,ls='--'); x.text(2.52,31,'needed: 30 %',ha='right',fontsize=10); x.axhline(5,color=INK,lw=.8,ls=':'); x.text(-.48,5.8,'chance: 5 %',ha='left',fontsize=10)
x.set_xticks(range(3),[f"{N[r]}\n{int(t[t.judged_on==r].n.iloc[0])} collapses" for r in ['STE','GLBA','CHU']]); x.set(ylabel='Collapses inside the top 5 % (%)',ylim=(-1.5,72),xlim=(-.5,2.55)); x.set_title('The new score does not improve a list of old scars'); fig.legend(*x.get_legend_handles_labels(),loc='outside lower center',ncols=2)
# Shows: Test B: points with intervals, three unseen surveys across, share of collapses inside the top 5 % up, three lists. Distance alone catches 15, 4 and 6; adding the score 14, 3 and 6.
# Methods:
# 1. Lists were fitted on two surveys and judged on the third; distance alone needs no fitting.
# 2. A collapse counts as inside if its slope scores within the top 5 % of the searched steep ground on its date.
# 3. Bars are exact binomial 95 % intervals; numbers beside points are collapses caught.
fig.savefig(B+'fig3_testB.png'); check_figure(fig,B+'fig3_testB.png',final_width_in=8,min_pt=8); plt.close(fig)
