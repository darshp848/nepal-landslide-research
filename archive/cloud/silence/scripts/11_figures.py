"""The three figures. usage: exec in a cell or python 11_figures.py TABLE_DIR OUT_DIR"""
import sys,os,numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T,O=(sys.argv+['',''])[1:3] if __name__=='__main__' and len(sys.argv)>2 else (TABLES,OUTF)
B,R_,G='#1f5fa8','#c0531b','#6B6B6B'
r=pd.read_csv(T+'/rates.csv'); r=r[r.group=='judged']
fig,ax=plt.subplots(figsize=(6.6,3.6),layout='constrained')
names=['(a) one gauge silent','(b) two neighbours,\nin downstream order','(c) as b, others\nstill reporting','(d) as c, river\nwas rising']; y=np.arange(4)[::-1]; fl=0.01
ax.axvspan(fl*.5,2,color='#d9e8d9',lw=0); ax.axvspan(2,12,color='#eef4e4',lw=0); ax.axvspan(52,400,color='#f6dfd6',lw=0)
for yy,(_,x) in zip(y,r.iterrows()):
    lo=min(x.river_lo,x.week_lo,x.poisson_lo); hi=max(x.river_hi,x.week_hi,x.poisson_hi); v=x.per_river_year
    ax.plot([max(lo,fl),hi],[yy,yy],color=B,lw=2); ax.plot(max(v,fl),yy,'o',ms=8,color=B if v>0 else 'white',mec=B); ax.annotate(f'{v:.2g}' if v<10 else f'{v:.0f}',(max(v,fl),yy),xytext=(0,8),textcoords='offset points',ha='center')
ax.set_xscale('log'); ax.set_xlim(fl*.7,400); ax.set_ylim(-.6,4.1); ax.set_yticks(y,names); ax.set_xticks([.01,.1,1,10,100],['0.01','0.1','1','10','100']); ax.set_xlabel('False alarms per river and year (bars: widest 95% interval)')
for x_,t in ((.13,'siren: at most 2'),(4.9,'duty: at most 12'),(145,'drop: over 52')): ax.text(x_,3.68,t,ha='center',fontsize=9,color='#444444')
ax.set_title('False alarms on ordinary days, %d rivers, %.0f river-years'%(r.rivers.iloc[0],r.river_years.iloc[0]))
F1=fig; fig.savefig(O+'/fig1_false_alarms.png')
g=pd.read_csv(T+'/storm_gauge_totals.csv').iloc[::-1]; fig,ax=plt.subplots(figsize=(6.6,5),layout='constrained'); y=np.arange(len(g))
ax.barh(y,g.gauges_risen_1m,color='#c9d6e4',label='rose 1 m or more'); ax.barh(y,g.gauges_silenced,color=R_,label='of these, fell silent 6 h or more')
for yy,s in zip(y,g.gauges_silenced): ax.annotate(str(s),(max(g.gauges_risen_1m.iloc[yy],1),yy),xytext=(5,0),textcoords='offset points',va='center',color=R_ if s else G)
yr=dict(zip(pd.read_csv('storms.csv').storm,pd.read_csv('storms.csv').first_day.str[:4])); ax.set_yticks(y,[f'{s} {yr[s]}' for s in g.storm]); ax.set_xlim(0,g.gauges_risen_1m.max()*1.12); ax.set_xlabel('Gauges'); ax.legend(loc='lower right'); ax.set_title('In big floods most gauges kept reporting')
F2=fig; fig.savefig(O+'/fig2_floods.png')
c=pd.read_csv(T+'/interval_calculation.csv'); fig,ax=plt.subplots(figsize=(6.6,3.6),layout='constrained'); x=np.arange(len(c))
ax.bar(x,c.minutes_from_water_to_alarm_mean,width=.5,color='#9db7d3'); ax.errorbar(x,c.minutes_from_water_to_alarm_mean,yerr=[c.minutes_from_water_to_alarm_mean-(c.report_every_min+10),c.minutes_from_water_to_alarm_longest-c.minutes_from_water_to_alarm_mean],fmt='none',ecolor='#333333',capsize=4)
for v,k,ls in ((5,B,'--'),(15,R_,'-')): m=20000/v/60; ax.axhline(m,color=k,ls=ls,lw=1.5); ax.text(-.42,m+2,f'water at a town 20 km on, {v} m/s: {m:.0f} min',color=k,va='bottom')
ax.set_xticks(x,[f'every {d} min' for d in c.report_every_min]); ax.set_ylabel('Minutes after the water\nhits the gauge'); ax.set_xlabel('How often the gauge reports'); ax.set_title('Calculated wait until silence rings (bar: mean, line: range)'); ax.set_ylim(0,145)
F3=fig; fig.savefig(O+'/fig3_interval.png')
