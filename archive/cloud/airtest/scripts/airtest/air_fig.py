"""Figure of the air test."""
import os,json,numpy as np,pandas as pd; exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read()) if os.environ.get("CS_PLUGINS") else None
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P='./work/fc/at/'; O=json.load(open(P+'airtest_result.json')); D=pd.read_pickle(P+'flag.pkl'); Q=pd.read_pickle(P+'quiet.pkl'); D=D[D.in233]; Q=Q[Q.fu.isin(D.unit)]; apply_figure_style(); fig,ax=plt.subplots(1,2,figsize=(7.0,3.3),layout='constrained',gridspec_kw=dict(width_ratios=[1.35,1]))
a=ax[0]; a.plot(Q.dh,Q.vL,'x',color='.7',ms=3,label='matched quiet patches (465)'); a.plot(D.dh,D.vL,'o',color='#E9A07A',ms=3,label='the 233 units')
for x,k in ((-150,'below'),(0,'level'),(200,'above')):
    for s,c,mk,l in (('the233','#A33C00','o','median, 233 units'),('B_quiet','#333333','D','median, quiet')): q=O[s][k]; v,(lo,hi)=q['value'],q['range']; a.errorbar(x,v,yerr=[[v-lo],[hi-v]],fmt=mk,color=c,ms=6,capsize=3,zorder=5,label=l if x==0 else None)
for x in (-50,50): a.axvline(x,color='.6',lw=.8,ls='--')
for x,t in ((-260,'below'),(0,'level'),(300,'above')): a.text(x,9.4,t,ha='center',va='center',fontsize=7,color='#6B6B6B')
n=int(((abs(Q.dh)>520)|(Q.vL.abs()>9)).sum()+((abs(D.dh)>520)|(D.vL>9)).sum()); print('outside the axes',n); a.set_xlim(-520,520); a.set_ylim(-6,10); a.set_xlabel('Height above the reference around it (m)'); a.set_ylabel('Speed in 72-96 day pairs (cm/yr)'); a.set_title('Speed does not grow with height'); a.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncols=2)
a=ax[1]; z=O['season_the233']; L=O['leave_one_year_the233']; rows=[('Both dates in\none season',z['same']['clearly'],z['same']['measurable']),('Both dates in\nMay-October',z['su']['clearly'],z['su']['measurable']),('Both dates in\nNovember-April',z['wi']['clearly'],z['wi']['measurable']),('Any one year\nleft out',L['survive'],L['n'])]
for i,(l,k,n) in enumerate(rows): p=k/n; c=(p+1.92/n)/(1+3.84/n); h=1.96*np.sqrt(p*(1-p)/n+.96/n/n)/(1+3.84/n); a.errorbar(100*p,-i,xerr=[[100*(p-c+h)],[100*(c+h-p)]],fmt='o',color='#A33C00',capsize=3); a.text(100*p,-i+.27,f'{k} of {n}',ha='center',fontsize=8)
a.plot([60,60],[-3.35,-2.5],color='.4',lw=1,ls='--'); a.text(58,-3.2,'mark: 60 %',fontsize=7,color='#6B6B6B',ha='right',va='center'); a.set_yticks([0,-1,-2,-3],[r[0] for r in rows]); a.set_ylim(-3.6,.6); a.set_xlim(0,105); a.set_xlabel('Still clearly downslope (%)'); a.set_title('Holds in summer; winter barely tested')
panel_letter(ax[0],'a',dx=-.12); panel_letter(ax[1],'b',dx=-.4); f='./work/fc/deliver3/fig5_airtest.png'; fig.savefig(f); check_figure(fig,f,final_width_in=7.2,min_pt=7)
