# Notebook cell as run
p=W+'/frontier_src.md'; s=open(p).read()
def sub(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
sub("It catches 96 % of full-size","It catches {P1} % of full-size")
sub("The published signal had never been compared with quiet times. My blind search found it:","The paper that reported this signal tested no quiet period. My blind search found it (Figure 2):")
sub("village emptied before about 9 Mm³ fell","about 300 villagers left before some 9 Mm³ fell")
sub("Alaska: place and size in 3–4 minutes, prototype since 2023","Alaska: place and size from the first 3 minutes of records, nine past slides; prototype since 2023")
sub("The latter lies just under the limit (Figure 1).","The latter lies just under the limit (Figure 1). Reading the ratio at its peak would catch it, but I chose that afterwards, so it needs a blind test.")
sub("Today Kakani's data","On 24 December 2026 Kakani's data")
sub("cell broadcast reaches phones in about 10 s","cell broadcast reaches phones in about 10 s (Geoprevent; GSMA/ITU)")
sub("(Meena preprint, from the packet)","(Meena 2026 preprint, from the packet)")
sub("about 20 % of steep ground is hidden from radar","near this site about 20 % of steep ground is poorly seen by radar")
open(p,'w').write(s); shutil.copy(p,'frontier/scripts/frontier_src.md')
f=open(W+'/finish.py').read()
if "P1=" not in f: f=f.replace("P01=f\"","P1=f\"{P[1.0]:.0f}\",P01=f\"")
open(W+'/finish.py','w').write(f); shutil.copy(W+'/finish.py','frontier/scripts/finish.py')
r=subprocess.run([sys.executable,W+'/finish.py','frontier',W],capture_output=True,text=True); print(r.stdout,r.stderr[-1500:])

K=pd.read_csv('frontier/ranking.csv')
fig,ax=plt.subplots(1,2,figsize=(7.1,3.5),layout='constrained',gridspec_kw=dict(width_ratios=[1,1.05]))
a=ax[0]; a.plot(sv.index[:61] if 'sv' in globals() else [],[] if 'sv' not in globals() else sv.values[:61])
V=pd.read_csv('frontier/t3_people_in_time.csv'); sv=V[(V['pop']=='con')&(V.h_m==20)&(V.need_min==10)].set_index('alarm_min').people_in_time/1000
a.cla(); a.plot(sv.index[:61],sv.values[:61],color='#1f5fa8',lw=2)
for m_,l_,tx,ty,ha in ((4,'seismic alarm',6,43.6,'left'),(10,'phone call',14,42.8,'left'),(12.8,'two keys',9,40.2,'right'),(22.8,'two silent gauges',26,41.4,'left'),(38.8,'SMS of 26 Aug',41,37.1,'left')):
    y=float(np.interp(m_,sv.index,sv.values)); a.plot(m_,y,'o',ms=5,color='#b3203a' if 'SMS' in l_ else 'k',zorder=4)
    a.annotate(l_,(m_,y),xytext=(tx,ty),fontsize=8,ha=ha,va='center',arrowprops=dict(arrowstyle='-',color='#6B6B6B',lw=.6,shrinkB=3))
a.set_xlim(0,61); a.set_ylim(33,44.5); a.set_xlabel('Minutes from collapse to alarm'); a.set_ylabel('Residents with 10 min left (thousand)'); a.set_title('Ten minutes keeps most of the gain',loc='left')
b=ax[1]; K=K.sort_values('share_top3'); y=np.arange(len(K)); nm={4:'Desk rule: phone call',1:'Seismic alarm',29:'Speeding-up small quakes',2:'Two silent gauges',3:'Two keys',17:'Break-wire siren',19:'Machine may send',34:'Register of near misses',16:'"Shakes or roars: climb"'}
b.barh(y,K.share_top3*100,color='#a9c3de',height=.62,label='among the first three'); b.barh(y,K.share_first*100,color='#1f5fa8',height=.62,label='first')
b.set_yticks(y,[nm[i_] for i_ in K.id]); b.set_xlim(0,104); b.set_xlabel('Share of 5,000 random weightings (%)'); b.set_title('The desk rule leads under most weights',loc='left',x=-.3); b.legend(loc='lower right')
panel_letter(ax[0],'a',dx=-.16); panel_letter(ax[1],'b',dx=-.52)
print(K[['id','share_first','share_top3']])
# Shows: fig3_minutes_ranking.png: Value of a minute and ranking, line and bars: residents with 10 min left by alarm time; share of random weightings that rank each idea high. A 10-min phone call keeps 41,683 residents in time; the desk rule is first in 55 %.
# Changed: labels moved off the line, and the small-quake idea has a lower chance of working after its failed test.
# Methods: fig3_minutes_ranking.png
# 1. The river was traced from the collapse to Devghat in the Copernicus 30 m terrain model.
# 2. Residents (WorldPop 2020) within 1 km of the river and at most 20 m above it were counted; workers, traders, travellers and the China side are missing.
# 3. Each place got the reported arrival time of the flow on 26 August 2026, interpolated between gauges.
# 4. The nine best ideas were scored on person-minutes gained, chance of working (our judgement, low to high) and speed of testing.
# 5. The weights on the three scores and the chances were drawn at random 5,000 times and the ideas ranked each time.
fig.savefig('frontier/fig3_minutes_ranking.png'); check_figure(fig,'frontier/fig3_minutes_ranking.png',final_width_in=7.2,min_pt=7); plt.close(fig)

fig,ax=plt.subplots(1,2,figsize=(7.1,3.4),layout='constrained')
a=ax[0]; a.fill_between([50,103],20,260,color='#f3dede',zorder=0); a.text(52,190,'strict rule rings here',fontsize=8,color='#8c1229',va='center')
a.scatter(n0.last3h_share*100,n0.N.clip(lower=-6),s=14,c='#7a7a7a',edgecolors='white',linewidths=.4,label='148 ordinary nights')
for w_ in ('TARGET','CHAMAR'): r_=N_[N_.window==w_].iloc[0]; a.scatter(r_.last3h_share*100,r_.N,s=48,c='#b3203a',marker='D',edgecolors='white',zorder=5)
a.annotate('night before 26 Aug',(69,62),xytext=(60,110),fontsize=8,color='#8c1229',arrowprops=dict(arrowstyle='-',color='#8c1229',lw=.6)); a.annotate('night before\n10 Oct',(30,-3),xytext=(27,60),fontsize=8,color='#8c1229',ha='center',arrowprops=dict(arrowstyle='-',color='#8c1229',lw=.6))
a.set_yscale('symlog',linthresh=20,linscale=1.2); a.set_yticks([0,10,20,50,100,200],['0','10','20','50','100','200']); a.set_ylim(-8,260); a.set_xlim(-3,103)
a.set_xlabel('Matches in the last 3 of 9 hours (%)'); a.set_ylabel('Look-alikes in 9 h, above chance'); a.set_title('Ordinary nights rarely look like that one',loc='left'); a.legend(loc='upper left',handletextpad=.2,borderpad=.1,bbox_to_anchor=(0,1.0))
b=ax[1]
for ev,c_,ls_ in (('main','#b3203a','-'),('10 Oct','#1f5fa8',(0,(4,2)))): g=G[G.event==ev]; b.plot(-g.hours_before,g.N,color=c_,lw=1.8,ls=ls_)
b.axhline(20,color='#6B6B6B',lw=.8,ls=':'); b.text(-59,21,'strict rule needs 20',fontsize=7,color='#6B6B6B',va='bottom')
b.axvline(-2.58,color='k',lw=.8,ls=':'); b.text(-3.8,63,'strict rule rings\n2.6 h before',ha='right',va='top',fontsize=8)
b.text(-27,13,'before 26 Aug',color='#8c1229',fontsize=8,ha='center'); b.text(-30,-6.5,'before 10 Oct',color='#1f5fa8',fontsize=8,ha='center')
b.set_xlim(-60,1.5); b.set_ylim(-11,68); b.set_xlabel('Hours before the collapse'); b.set_ylabel('Look-alikes in the past 9 h, above chance'); b.set_title('One collapse announced itself, one did not',loc='left')
panel_letter(ax[0],'a',dx=-.16); panel_letter(ax[1],'b',dx=-.16)
# Shows: fig2_small_quakes.png: Repeating small quakes at Kakani, scatter and lines: family size by share in the last 3 h; family size over time before two collapses. No ordinary night of 148 enters the alarm zone; 26 August reached 62, 10 October none.
# Changed: shorter axis names, the 20-match limit drawn in the right panel; the data are the same.
# Methods: fig2_small_quakes.png
# 1. A blind search ran on 9-hour records of one open station, Kakani, 58 km from the August collapse: pick bursts at 1 to 8 Hz, find the burst with most look-alikes, stack them, and count matches of the stack.
# 2. Matches of the time-reversed stack are subtracted as chance level; nights with steady machine noise can score below zero and are drawn at -6 at the lowest.
# 3. Settings were tuned on the night before 26 August only, then frozen.
# 4. Ordinary nights are random dates from July 2023 to July 2026 at the same clock hours, kept if at least 90 % of the record exists.
# 5. The right panel slides the 9-hour window in 30-minute steps and uses only data already recorded at each step.
fig.savefig('frontier/fig2_small_quakes.png'); check_figure(fig,'frontier/fig2_small_quakes.png',final_width_in=7.2,min_pt=7); plt.close(fig)