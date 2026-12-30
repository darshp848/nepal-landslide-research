"""Rates, base-rate arithmetic and both figures. Usage: python compute_and_plot.py zhong.xlsx outdir
zhong.xlsx = file in doi:10.5281/zenodo.10458200. 4,775 units = rows in hma_glaciers_two_conditions.csv, doi:10.5281/zenodo.24216450."""
import sys,re,numpy as np,pandas as pd
from scipy import stats
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
src,out=sys.argv[1:3]
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'text.color':'#191919','axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#191919','axes.edgecolor':'#cccccc'})
z=pd.read_excel(src,header=1); z.columns=[str(c).strip() for c in z.columns]
z['yr']=z['Date'].astype(str).str.extract(r'((?:19|20)\d\d)')[0].astype(float)
z=z[pd.to_numeric(z.ID,errors='coerce').notna()].copy()
num=lambda s:(lambda n:float(n[0]) if n else np.nan)(re.findall(r'\d+\.?\d*',str(s)))
z['vol']=z['Source volume (10^6 m^3)'].map(num)          # lower end where a range is given
r=z[z.yr>=2000]; b=r[r.vol>=10]
n=int((~b.Trigger.astype(str).str.contains('Earthquake')).sum()); T=23; N=4775
lo,hi=stats.chi2.ppf(.025,2*n)/2,stats.chi2.ppf(.975,2*n+2)/2; base=n/T/N
print(f'{n} unshaken collapses >=10 Mm3 in {T} yr = {n/T:.2f}/yr ({lo/T:.2f}-{hi/T:.2f}); no volume: {int(r.vol.isna().sum())}')
ppv=lambda s,f,p:s*p/(s*p+f*(1-p))
pd.DataFrame([(x,x*N,ppv(11/30,x,base),ppv(1,x,base)) for x in [1e-4,3e-4,1e-3,3e-3,1e-2,5e-2]],columns=['false_alarm_rate_per_slope_year','false_alarms_per_year_4775_units','precision_if_37pct_caught','precision_if_all_caught']).to_csv(out+'/base_rate_table.csv',index=False)
for f in (.01,3e-4): print('clean slope-years needed to show rate <',f,round(np.log(.05)/np.log(1-f)))
rows=[('SATELLITE RADAR',),('Failures with acceleration seen beforehand\n(30 Chinese landslides, Zeng 2024)',11,30),('Failures with enough data for a time forecast\n(same 30, Zeng 2024)',8,30),('Bulletin anomalies given a cause\n(Valle d’Aosta, Confuorto 2021)',598,3324),('Labelled motion signals re-found by a neural net\n(same-region test, Mondini 2026 preprint)',109,117),('GROUND SENSORS',),('Sites with a falsely detected acceleration onset\n(Leinauer 2023)',2,14),('Red alerts that ended in collapse\n(Veslemannen, Kristensen 2021)',1,16),('SEISMIC',),('Slope-failure alarms that were real\n(2019 replay, Wenner 2021)',3,7),('Detections confirmed by imagery\n(Prince William Sound, Karasözen 2025)',7,28)]
fig,ax=plt.subplots(figsize=(10,7.4)); y=0; yt=[];yl=[];tab=[]
for q in rows:
    if len(q)==1: ax.text(-.02,y,q[0],transform=ax.get_yaxis_transform(),ha='right',va='center',fontsize=9.5,fontweight='bold',color='#666666'); y-=.75; continue
    t,k,m=q; c=stats.binomtest(k,m).proportion_ci(method='wilson'); tab.append((t.replace('\n',' '),k,m,k/m,c.low,c.high))
    ax.plot([c.low*100,c.high*100],[y,y],color='#84b9f3',lw=5,solid_capstyle='round'); ax.plot(k/m*100,y,'o',ms=9,color='#1757ac',mec='white',mew=1.5)
    ax.text(103,y,f'{k/m*100:.0f}%  ({k:,} of {m:,})',va='center',fontsize=10.5); yt.append(y);yl.append(t); y-=1
pd.DataFrame(tab,columns=['measure','k','n','share','low95','high95']).round(4).to_csv(out+'/rates_with_intervals.csv',index=False)
ax.set_yticks(yt,yl); ax.tick_params(length=0); ax.set_xlim(0,100); ax.set_ylim(y+.3,.5); ax.xaxis.grid(True,color='#ececec'); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
ax.set_xlabel('Share of cases (%). Bar: 95% Wilson interval, computed here from the published counts')
ax.set_title('Published warning and detection rates mostly rest on few cases',loc='left',x=-.42,fontsize=15,fontweight='bold',pad=14)
fig.savefig(out+'/fig1_published_rates.png',dpi=170,bbox_inches='tight')
f=np.logspace(-5,-1,300); fig,ax=plt.subplots(figsize=(9.5,5.6))
for s,c,l in [(1,'#257de0','If every collapse were caught'),(11/30,'#f47230','If 37% were caught (share in Zeng 2024)')]:
    ax.fill_between(f*100,ppv(s,f,lo/T/N)*100,ppv(s,f,hi/T/N)*100,color=c,alpha=.16,lw=0); ax.plot(f*100,ppv(s,f,base)*100,color=c,lw=2,label=l)
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_ylim(.02,100); ax.set_xlim(1e-3,10); ax.minorticks_off()
ax.set_xticks([.001,.01,.1,1,10],['0.001%','0.01%','0.1%','1%','10%']); ax.set_yticks([.1,1,10,100],['0.1%','1%','10%','100%']); ax.grid(True,color='#ececec')
for x in (.01,.1,1):
    v=ppv(11/30,x/100,base)*100; k=x/100*N; ax.plot(x,v,'o',ms=8,color='#f47230',mec='white',mew=1.5)
    ax.annotate((f'{k:.1f}' if k<10 else f'{k:.0f}')+' false alarms a year',(x,v),xytext=(-14,-20),textcoords='offset points',ha='right',fontsize=10)
ax.set_xlabel('False-alarm rate per slope per year'); ax.set_ylabel('Share of alarms followed by a large collapse'); ax.legend(frameon=False,loc='upper right')
ax.set_title('A 1% yearly false-alarm rate buries the real collapses',loc='left',fontsize=15,fontweight='bold',pad=30)
ax.text(0,1.03,f'{N:,} steep glacier units, High Mountain Asia; about {n/T:.2f} unshaken collapses ≥10 million m³ a year (2000–2022)',transform=ax.transAxes,fontsize=10,color='#666666')
fig.text(.05,-.07,'Computed here from the Zhong 2024 inventory and the Li 2026 glacier list. Shading: 95% Poisson interval on the collapse rate.\n15 inventory entries since 2000 have no volume, so the true collapse rate may be higher.',fontsize=9,color='#666666')
fig.savefig(out+'/fig2_base_rate.png',dpi=170,bbox_inches='tight')
