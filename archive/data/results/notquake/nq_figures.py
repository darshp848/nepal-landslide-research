import os
try:  # load Claude Science's figure helpers
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
import numpy as np, pandas as pd, matplotlib.pyplot as plt
apply_figure_style(sizes=(9,8,7))
K=pd.read_csv('notquake/cases.csv'); K=K[K.tested=='yes']; S=pd.read_csv('notquake/summary.csv').set_index('rule')
HIT,MISS,INK='#1f5fbf','#c4581a','#444444'
# ---------- figure 1
fig,ax=plt.subplots(1,3,figsize=(7.1,3.0),sharex=True,sharey=True,layout='constrained')
for i,(c,t,r) in enumerate((('second_rule_alarm_s','Second rule (frozen)','Second rule (frozen)'),('rule_c_alarm_s','Rule C','Rule C with filter'),('rival_alarm_s','Rival: slow waves only','Rival: slow waves only'))):
    a=ax[i]; h=K[c]<=180; a.fill_between([2.8,150],10,500,color='#e9eef6',lw=0,zorder=0)
    a.plot(K.near_station_km[~h],K.volume_Mm3[~h],'x',color=MISS,ms=4.5,mew=1.2,label='missed',zorder=2); a.plot(K.near_station_km[h],K.volume_Mm3[h],'o',color=HIT,ms=5.5,mec='white',mew=.5,label='caught within 3 min',zorder=3)
    a.set(xscale='log',yscale='log',xlim=(2.8,380),ylim=(3.6,500)); a.set_xticks([5,10,20,50,100,300],['5','10','20','50','100','300']); a.set_yticks([5,10,20,50,100,300],['5','10','20','50','100','300']); a.minorticks_off()
    a.set_title(f'{t}\n{int(S.loc[r,"mark_caught"])} of {int(S.loc[r,"mark_n"])} in the shaded group'); panel_letter(a,'abc'[i],dx=-.10 if i else -.24)
ax[0].set_ylabel('Volume (million m³)'); ax[1].set_xlabel('Distance to the nearest usable station (km)')
fig.legend(*ax[2].get_legend_handles_labels(),loc='outside lower center',ncols=2)
# Shows: fig1_caught_missed.png: Past collapses caught or missed: three scatter panels, station distance across, volume up, both log. Within 150 km and 10 million m3 or more, the second rule caught 7 of 32, Rule C 5 and the slow-wave rival 26.
# Changed: labels and legend moved so that nothing overlaps; data as before.
# Methods: fig1_caught_missed.png
# 1. 49 collapses since 2000 with a published time and volume and an open broadband record within 300 km; one point each.
# 2. Volume is the best published value; for two of these cases it is the published mass divided by 2.6 t per cubic metre.
# 3. Each rule was run unchanged on the record from 75 min before the collapse; stations were chosen by distance and gaps only.
# 4. Caught: first alarm between 60 s before (or the published time error, if larger) and 180 s after the published time.
# 5. Shaded: the group the pass mark applies to, 10 million cubic metres or more within 150 km.
fig.savefig('notquake/fig1_caught_missed.png'); check_figure(fig,'notquake/fig1_caught_missed.png',final_width_in=7.2,min_pt=7); plt.close(fig)
# ---------- figure 2
fig,a=plt.subplots(figsize=(5.4,3.7),layout='constrained')
a.fill_between([50,100],.8,5,color='#dcefe0',lw=0,zorder=0); a.text(52,1.0,'passes both marks',color='#2c6b3a',fontsize=8,va='bottom')
a.axvline(50,color=INK,lw=.8,ls='--',ymin=.0); a.axhline(5,color=INK,lw=.8,ls='--')
P={'Second rule (frozen)':('o',HIT,'Second rule (frozen)',(6,-13)),'Lower limit (-0.2)':('s','#6a51a3','Lower limit',(7,-11)),'Rule C with filter':('D',MISS,'Rule C',(6,-14)),'Rule C without filter':('d','#8c6d31','Rule C, no filter',(8,6)),'Rival: slow waves only':('^','#333333','Rival: slow waves only',(-62,9))}
for r,(m,c,l,o) in P.items():
    s=S.loc[r]; x,y=s.mark_pct,s.fa_checked
    a.plot([s.mark_lo4,s.mark_hi4],[y,y],color=c,lw=.8); a.plot([s.mark_lo,s.mark_hi],[y,y],color=c,lw=2); a.plot([x,x],[s.fa_checked_lo4,s.fa_checked_hi4],color=c,lw=.8); a.plot([x,x],[s.fa_checked_lo,s.fa_checked_hi],color=c,lw=2)
    a.plot(x,y,m,color=c,ms=7,mec='white',mew=.7,zorder=4); a.annotate(l,(x,y),xytext=o,textcoords='offset points',fontsize=8,color=c if c!='#8c6d31' else '#6f5522')
a.set(yscale='log',xlim=(0,100),ylim=(.8,500),xlabel='Collapses caught within 3 min (%)',ylabel='False alarms a year per station,\nafter the earthquake-list check',title='No rule reaches both marks'); a.set_yticks([1,2,5,10,20,50,100,200],['1','2','5','10','20','50','100','200']); a.minorticks_off()
# Shows: fig2_marks.png: Rules against the two pass marks: scatter, share of collapses caught across, false alarms a year up on a log scale, five rule versions. None lies in the passing corner; the rival catches 81 % but gives 222 false alarms a year.
# Changed: labels and legend moved so that nothing overlaps; data as before.
# Methods: fig2_marks.png
# 1. Across: share of the 32 collapses of 10 million cubic metres or more within 150 km caught within 3 min.
# 2. Up: alarms on 582 random station-days on the same stations that no listed quake of magnitude 5.5 or more explains, as a yearly rate.
# 3. Thick bars: exact 95 % intervals. Thin bars: 98.75 % intervals, which allow for four rules having been tested.
# 4. Dashed lines: the pass marks set before the test, 50 % caught and 5 false alarms a year.
fig.savefig('notquake/fig2_marks.png'); check_figure(fig,'notquake/fig2_marks.png',final_width_in=5.4,min_pt=7); plt.close(fig)
# ---------- figure 3
fig,ax=plt.subplots(1,2,figsize=(6.85,3.1),layout='constrained',gridspec_kw=dict(width_ratios=[1.05,1]))
L=[('ratio too low (looks like a quake)','Too much fast shaking:\nlooks like a quake'),('too weak in slow waves, near station','Slow waves too weak,\nnear station'),('earthquake at the same time','Distant quake\nat the same time'),('fast shaking too weak','Fast shaking too weak'),('too weak in slow waves, second station only','Slow waves too weak,\nsecond station only')]
n=[int((K.second_rule_result==k).sum()) for k,_ in L]; a=ax[0]; y=np.arange(len(L)); a.barh(y,n,color=MISS,height=.62); a.set_yticks(y,[l for _,l in L]); a.invert_yaxis(); a.tick_params(axis='y',length=0)
for i,v in zip(y,n): a.text(v+.3,i,str(v),va='center',fontsize=8)
a.set_xticks([0,5,10,15,20]); a.set(xlabel='Collapses missed by the second rule',xlim=(0,20),title=f'Why {sum(n)} of {len(K)} were missed'); panel_letter(a,'a',dx=-.62)
a=ax[1]; z=K[K.quake_same_time.isna()&(K.slow_rise_near>=10)]; h=z.second_rule_alarm_s<=180
a.axhline(.025,color=INK,lw=.9,ls='--'); a.plot(z.near_station_km[~h],z.log10_slow_over_fast_at_peak[~h],'x',color=MISS,ms=5,mew=1.2,label='missed'); a.plot(z.near_station_km[h],z.log10_slow_over_fast_at_peak[h],'o',color=HIT,ms=5.5,mec='white',mew=.5,label='caught')
a.text(3,.07,'limit of the rule',fontsize=7,color=INK); a.set(xscale='log',xlim=(2.8,230),ylim=(-1.4,1.35),xlabel='Distance to the nearest usable station (km)',ylabel='log₁₀ (slow / fast shaking) at the peak',title='Close stations see too much fast shaking'); a.set_xticks([5,10,20,50,100,200],['5','10','20','50','100','200']); a.minorticks_off(); a.legend(loc='upper left'); panel_letter(a,'b',dx=-.17)
# Shows: fig3_why_missed.png: Why the second rule missed 41 collapses: bars by cause, and slow-to-fast ratio against station distance. The largest group, 17, had too much fast shaking; the ratio rises with distance (rank correlation 0.67).
# Changed: labels and legend moved so that nothing overlaps; data as before.
# Methods: fig3_why_missed.png
# 1. Each miss gets one cause by fixed tests in an order set before the test; a distant quake at the same time is asked first.
# 2. Right: the 32 collapses with no quake at the same time and slow waves at least 10 times the noise at the near station.
# 3. The ratio is the largest slow shaking (20-50 s waves) over the fast shaking (1-5 Hz) when the slow waves peak.
# 4. Dashed line: the frozen limit; a point below it at its peak can still be caught if it crossed the line earlier.
fig.savefig('notquake/fig3_why_missed.png'); check_figure(fig,'notquake/fig3_why_missed.png',final_width_in=7.2,min_pt=7); plt.close(fig)
print(n,len(z))
