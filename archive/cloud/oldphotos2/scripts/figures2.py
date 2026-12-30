"""Figures of oldphotos2 from the tables written by scores2.py. usage: figures2.py TABLES OUT"""
import sys,os,json,numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D as L
from matplotlib.patches import Patch
T,O=sys.argv[1],sys.argv[2]
try: exec(open(os.environ['CS_PLUGINS']+'/claude-science/skills/sci-core-figure-style/kernel.py','rb').read())
except (KeyError,OSError):
    print('figure helpers not loaded'); check_figure=lambda *a,**k:None
    def apply_figure_style(**k): plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'savefig.dpi':400,'savefig.bbox':'tight','xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':8})
apply_figure_style(sizes=(9,8,7)); R,G,K='#C2410C','#9A9A9A','#222222'
D=pd.read_csv(T+'/speeds.csv'); S=pd.read_csv(T+'/scores.csv'); U=D[(D.window=='W10')&(~D.earthquake)&(D.status=='usable')].copy(); LK=pd.read_csv(T+'/like_slope_speeds.csv')
U['above95']=U.above95.astype(str)=='True'; U['strict']=U.above95_and_visible.astype(str)=='True'; U['key']=U.speed_m_yr-U.like_p95_m_yr; U=U.sort_values(['above95','key']).reset_index(drop=True); X=(-1.5,2.5)
# figure 1
fig,a=plt.subplots(figsize=(6.6,.185*len(U)+1.5),layout='constrained')
for i,r in U.iterrows():
    v=LK[(LK.site==r.site)&(LK.window=='W10')].speed_m_yr; g=np.random.default_rng(i); a.scatter(np.clip(v,*X),i+g.uniform(-.24,.24,len(v)),s=2.5,color='#BDBDBD',lw=0,zorder=1); a.plot([r.like_p95_m_yr]*2,[i-.36,i+.36],color=K,lw=1.3,zorder=3)
    a.plot(np.clip([r.range5_m_yr,r.range95_m_yr],*X),[i,i],color=R,lw=1,zorder=2); a.scatter(np.clip(r.speed_m_yr,*X),i,s=26,marker='D',facecolor=R if r.above95 else 'w',edgecolor=R,lw=1.1,zorder=5)
a.set_yticks(range(len(U)),[f'{n} {f[:4]}' for n,f in zip(U.name,U.failure)]); a.set_ylim(-.8,len(U)-.2); a.set_xlim(X[0]-.08,X[1]+.08); a.axvline(0,color='#999',lw=.7,ls=':',zorder=0); a.set_xlabel('Downslope speed in the last ten years (m per year; clipped at the edges)')
a.set_title(f'{int(U.above95.sum())} of {len(U)} new failures moved faster than 95 % of slopes like them')
fig.legend(handles=[L([],[],marker='D',color=R,mfc=R,ms=5,lw=1,label='fell, above the line (bar: 5–95 % range)'),L([],[],marker='D',color=R,mfc='w',ms=5,lw=1,label='fell, not above the line'),L([],[],marker='o',color='#BDBDBD',ls='',ms=3,label='like slopes that stood'),L([],[],color=K,marker='|',ls='',ms=9,mew=1.3,label='speed 5 % of like slopes exceed')],loc='outside lower center',ncols=2)
fig.savefig(O+'/fig1_new_failures.png'); check_figure(fig,O+'/fig1_new_failures.png',final_width_in=7.2,min_pt=6.9); plt.close(fig)
# figure 2
rows=[('main','New failures (main score)'),('stricter','…and above the smallest visible creep'),('both runs pooled','Both runs together'),('kind: rock','Rock'),('kind: soil','Soil and debris'),('size_class: 5','5 million m³ or more'),('size_class: under','Under 5 million m³'),('ground: bare','Bare rock'),('ground: veg','Vegetation'),('ground: deb','Debris'),('no motion known','No motion known before'),('motion or an old','Motion or old slide known before')]
fig,a=plt.subplots(figsize=(7.0,3.9),layout='constrained'); y=0; yt=[];yl=[]
for i,(k,n) in enumerate(rows):
    m=S[S.score.str.startswith(k)]
    if not len(m): continue
    m=m.iloc[0]; y=-i-(.5 if i>2 else 0); c=R if i==0 else '#555555'; a.plot([100*m.low95,100*m.high95],[y,y],color=c,lw=2.2 if i==0 else 1.4); a.scatter(100*m.share,y,s=48 if i==0 else 26,color=c,zorder=4); yt.append(y); yl.append(n); a.text(101,y,f'{int(m.above)} of {int(m.usable)}',va='center',fontsize=8)
for x in (5,20,40): a.plot([x,x],[min(yt)-.6,.45],color='#888',lw=.8,ls=(0,(4,3)) if x>5 else ':',zorder=0)
for x,t in ((5,'luck'),(20,'drop below'),(40,'useful from')): a.text(x,.75,t,ha='center',fontsize=8,color='#555555')
a.set_yticks(yt,yl); a.set_xlim(0,100); a.set_ylim(min(yt)-.6,1.25); a.set_xticks(range(0,101,20)); a.set_xlabel('Failures above the speed that 5 % of like slopes exceed (%), with 95 % interval'); 
fig.savefig(O+'/fig2_scores.png'); check_figure(fig,O+'/fig2_scores.png',final_width_in=7.2,min_pt=6.9); plt.close(fig)
# figure 3
J=pd.read_csv(T+'/w10_against_p2.csv'); J['a']=J.above95.astype(str)=='True'; J['b']=J.above95_P2.astype(str)=='True'
fig,a=plt.subplots(figsize=(4.9,4.5),layout='constrained'); a.axhspan(95,104,color='#F6DDD2',lw=0,zorder=0); a.axvspan(95,104,color='#E4E4E4',lw=0,zorder=0)
q=J[J.a]; a.scatter(q.percentile_among_like_P2,q.percentile_among_like,s=38,marker='D',color=R,zorder=4,label='above the line in the last ten years'); q=J[J.b]; a.scatter(q.percentile_among_like_P2,q.percentile_among_like,s=38,marker='s',color=K,zorder=4,label='above the line only in the ten years before that'); q=J[~J.a&~J.b]; a.scatter(q.percentile_among_like_P2,q.percentile_among_like,s=24,facecolor='w',edgecolor='#777777',zorder=3,label='never above')
P=dict(brienz_2023=('Brienz',(-1,106),'left'),butangbunasi_2009=('Butangbunasi',(14,106),'left'),sikkim_2023=('South Lhonak',(39,106),'left'),bureya_2018=('Bureya',(82,106),'right'),chaos_2022=('Chaos Canyon',(94,120),'right'),assapaat_2021=('Assapaat',(88,113),'right'),chunchi_2021=('Chunchi',(92,81.2),'right'),meager_2010=('Mount Meager',(94,4.5),'right'))
for r in J.itertuples():
    if r.site in P: t,o,h=P[r.site]; x,y=r.percentile_among_like_P2,r.percentile_among_like; a.text(*o,t,ha=h,va='center',fontsize=8); y>95 and a.plot([x,o[0]+(1 if h=='right' else -1)*(1 if t!='Brienz' else 0) if t!='Brienz' else x],[y+2,o[1]-(2.2 if t=='Brienz' else 0)],color='#888',lw=.5,zorder=2)
a.set_xlim(-3,104); a.set_ylim(-3,124); a.set_xlabel('Rank 10–20 years before failure\n(% of like slopes that were slower)'); a.set_ylabel('Rank in the last 10 years\n(% of like slopes that were slower)'); a.set_xticks([0,20,40,60,80,95]); a.set_yticks([0,20,40,60,80,95]); a.set_title('Six that stood out had not stood out the decade before'); fig.legend(loc='outside lower center',ncols=1)
fig.savefig(O+'/fig3_how_long_before.png'); check_figure(fig,O+'/fig3_how_long_before.png',final_width_in=4.9,min_pt=6.9); plt.close(fig)
