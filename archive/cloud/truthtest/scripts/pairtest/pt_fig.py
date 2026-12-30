"""Figure of the pair-length test."""
import os,json,glob,numpy as np; exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read()) if os.environ.get("CS_PLUGINS") else None
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P='./work/fc/pt/'; D=json.load(open(P+'fig.json')); O=json.load(open(P+'pairtest_result.json')); L=json.load(open(P+'later.json')); apply_figure_style(); fig,ax=plt.subplots(1,2,figsize=(7.1,3.5),layout='constrained',gridspec_kw=dict(width_ratios=[1,1.05]))
a=ax[0]; x=np.arange(3); S=D['SP']
a.plot(x,S['planted'],'s--',color='#0072B2',label='planted steady motion')
for k,c,mk,l in (('flagged','#D55E00','o','flagged units'),('quiet','#4D4D4D','D','matched quiet units')): v=np.array([q['median'] for q in S[k]]); e=np.array([q['ci'] for q in S[k]]).T; a.errorbar(x,v,yerr=[v-e[0],e[1]-v],fmt=mk+'-',color=c,capsize=3,label=l)
VL=json.load(open('./work/fc/deliver2/pairtest_result.json'))['added_later']['very_long_by_the_written_rule']; a.plot(3,VL['very_long'],'o',mfc='white',mec='#D55E00',label=f"flagged, {VL['n']} units, added later"); a.set_xticks(range(4),['up to\n24','36-60','72-96','100-200']); a.set_xlim(-.3,3.3); a.set_ylim(-.3,6.9); a.set_yticks(range(0,6)); a.set_xlabel('Days between the two images'); a.set_ylabel('Median downslope speed (cm/yr)'); a.set_title('Speed halves in long pairs'); a.legend(loc='upper right')
a=ax[1]; s=O['splits']; R=[('All (the mark)',O['long']),('Facing north',s['north']),('Facing south',s['south']),('Rock or soil',s['rock or soil slope']),('Debris, rock glacier',s['debris on ice or rock glacier']),('Strongest 31',s['strong']),('May-October',s['May-Oct']),('November-April',s['Nov-Apr'])]
for i,(l,q) in enumerate(R): v,(lo,hi)=q['quotient'],q['quotient_ci']; a.errorbar(v,-i,xerr=[[v-lo],[hi-v]],fmt='o',color='#D55E00' if i==0 else '#4D4D4D',capsize=3)
v,lo,hi,n=D['fast']; a.errorbar(v,-8,xerr=[[v-lo],[hi-v]],fmt='o',mfc='white',color='#4D4D4D',capsize=3); a.set_yticks([-i for i in range(9)],[f"{l} ({q['n']})" for l,q in R]+[f'Faster units, later ({int(n)})'])
for q,t in ((.4,'error'),(.7,'holds')): a.axvline(q,color='.6',lw=.8,ls='--')
a.text(.38,.75,'mostly error',ha='right',va='center',fontsize=7,color='#6B6B6B'); a.text(.55,.75,'partly',ha='center',va='center',fontsize=7,color='#6B6B6B'); a.text(.72,.75,'holds',ha='left',va='center',fontsize=7,color='#6B6B6B'); a.set_ylim(-8.6,1.1); a.set_xlim(0,1.3); a.set_xlabel('Long / short speed, relative to planted motion'); a.set_title('In every group but winter')
panel_letter(ax[0],'a'); panel_letter(ax[1],'b',dx=-.62); f='./work/fc/deliver2/fig4_pairtest.png'; fig.savefig(f); check_figure(fig,f,final_width_in=7.2,min_pt=7)
