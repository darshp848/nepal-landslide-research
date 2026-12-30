# Notebook cell as run; needs the T1 cells first
fig,ax=plt.subplots(1,2,figsize=(7.1,3.5),layout='constrained')
a=ax[0]
a.semilogy(x,q['sLE'][i],color=BL,lw=1.8); a.semilogy(x,q['sLK'][i],color=BL,lw=1.8,ls=(0,(4,2))); a.semilogy(x,q['sHK'][i],color=OR,lw=1.5)
a.axhline(10,color=GR,lw=.8,ls=':'); a.axvline(35,color='k',lw=1)
a.set_xlim(-130,420); a.set_ylim(.2,20000); a.set_xticks([0,100,200,300,400]); a.set_xlabel('Seconds after the collapse began'); a.set_ylabel('Shaking, times ordinary noise')
a.text(215,1900,'slow waves,\nEverest, 131 km',color=BL,fontsize=8,va='center'); a.text(262,170,'fast shaking,\nKakani, 59 km',color=OR,fontsize=8,va='center'); a.text(60,.62,'slow waves, Kakani, 59 km',color=BL,fontsize=8,va='center'); 
a.text(26,5200,'second rule\nfires at 35 s',ha='right',fontsize=8,va='center'); a.text(-125,13,'limit: 10 x noise',color=GR,fontsize=7)
a.set_title('Two open stations heard it within a minute',loc='left')
b=ax[1]
for k,(c0,m0,l0) in st.items():
    d=D1[D1.kind==k]; b.scatter(d.slow_snr,d.R,c=c0,marker=m0,s=46 if k=='collapse' else 14,label=l0,zorder=4 if k=='collapse' else 2,edgecolors='white',linewidths=.4)
b.set_xscale('log'); b.set_xlim(.6,40000); b.set_ylim(-3.6,7); b.set_yticks([-3,-2,-1,0,1,2,3,4]); b.axvline(10,ymax=.76,color=GR,lw=.8,ls=':'); b.axhline(.025,color='k',lw=.8); b.text(33000,.12,'rule: above',ha='right',fontsize=7,va='bottom')
b.annotate('26 Aug, main',(94,.28),xytext=(260,.62),fontsize=7,color='#8c1229',va='center'); b.annotate('10 Oct',(109,-.045),xytext=(260,-.5),fontsize=7,color='#8c1229',va='center')
b.annotate('26 Aug, second',(2.8,.48),xytext=(.68,3.1),fontsize=7,color='#8c1229',arrowprops=dict(arrowstyle='-',color='#8c1229',lw=.6))
b.set_xlabel('Slow waves at Kakani, times ordinary noise'); b.set_ylabel('Slow-to-fast ratio at slow peak (log10)'); b.set_title('Seen whole, collapses sit between quakes',loc='left')
b.legend(loc='upper left',handletextpad=.3,borderpad=.2)
panel_letter(ax[0],'a'); panel_letter(ax[1],'b')
# Shows: fig1_seismic.png: Collapse against quakes, two panels: shaking over time at two stations; slow-to-fast ratio by slow-wave size. The second rule fires at 35 s; both strong collapses lie between nearby quakes (up to -0.33) and distant ones (from 1.18).
# Changed: labels moved off the lines and points, axes widened; the data are the same.
# Methods: fig1_seismic.png
# 1. Open vertical records from Kakani and Everest were corrected for instrument gain and split into slow waves (20 to 50 s) and fast shaking (1 to 5 Hz), using past data only.
# 2. Each value is divided by its own median noise from 65 to 5 minutes earlier.
# 3. The right panel takes each event at its largest slow wave: quakes of M4 or more within 300 km and quakes of M6.5 or more beyond 2,000 km, 2020 to 2026.
# 4. Left of the dotted line slow waves are too weak to judge, so the ratio there means nothing.
# 5. The line in the right panel is the limit of the second rule, set from quakes of 2020 to 2023 after the first rule had failed.
fig.savefig('frontier/fig1_seismic.png'); check_figure(fig,'frontier/fig1_seismic.png',final_width_in=7.2,min_pt=7); plt.close(fig)