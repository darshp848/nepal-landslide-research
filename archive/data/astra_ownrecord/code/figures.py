import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
ink='#132f40';teal='#006e69';red='#b44423';blue='#285aa3';grey='#496373';light='#e5eef2'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'axes.labelcolor':grey,'axes.edgecolor':light,
    'xtick.color':grey,'ytick.color':grey,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold',
    'axes.titlecolor':ink,'axes.titlesize':11,'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9})
def label(f,x,y,s,size=11,color=ink,w='normal',ha='left'):
    f.text(x,y,s,fontsize=size,weight=w,color=color,va='center',ha=ha)
def save(f,name):
    f.savefig(name+'.png',dpi=155,facecolor='white')
    plt.close(f)
c=pd.read_csv('collapse.csv')
f=plt.figure(figsize=(14,8.1))
label(f,.035,.948,'How fast was each point moving before it fell?',22,ink,'bold')
label(f,.035,.889,'Seven-day speed after removing the largest daily step. The two ratios compare that speed with the earlier high and the seasonal norm.',11,grey)
for j,L in enumerate([30,7,3,1]):
    x=.238+j*.185
    label(f,x+.086,.815,str(L)+(' day' if L==1 else ' days')+' before',13,ink,'bold','center')
    for i,h in enumerate(['mm/day','× high','× usual']):label(f,x+.026+i*.06,.765,h,10,grey,'bold','center')
label(f,.035,.765,'Site and sensor',11,grey,'bold')
for i,(s,k,title) in enumerate([('Preonzo','crack_1','Preonzo  ·  crack 1'),('Preonzo','crack_2','Preonzo  ·  crack 2'),
 ('Veslemannen','P1','Veslemannen  ·  P1'),('Veslemannen','P3','Veslemannen  ·  P3'),('Veslemannen','P6','Veslemannen  ·  P6'),
 ('Stampa','stampa2023_ext4A_displacement','Stampa  ·  block 4A'),('Grabengufer','GG02_1','Grabengufer  ·  GG02'),('Laengenschnee','LS11_1','Längenschnee  ·  LS11')]):
    y=.713-i*.061-(i>=5)*.044
    if i==5:label(f,.035,y+.054,'SHORT HISTORY OR LOCAL LOSS',9,grey,'bold')
    if i%2==0:f.add_artist(Rectangle((.03,y-.029),.94,.058,transform=f.transFigure,color='#f2f6f8',zorder=-2))
    label(f,.036,y,title,11,ink,'bold')
    for j,L in enumerate([30,7,3,1]):
        a=c[(c.site==s)&(c.sensor==k)&(c.lead==L)].iloc[0]
        for m,v in enumerate([a.g,a.g_over_max,a.g_over_usual]):
            x=.264+j*.185+m*.060
            hot=m==1 and v>1.5
            if hot:f.add_artist(Rectangle((x-.029,y-.028),.058,.056,transform=f.transFigure,color='#bae7db',zorder=-1))
            label(f,x,y,f'{v:.2f}' if np.isfinite(v) else '–',11,teal if hot else (ink if m==1 else grey),'bold' if m==1 else 'normal','center')
label(f,.035,.165,'Green marks more than 1.5 times the earlier high through 90 days before the event. B also needs the seasonal test and agreement.',10.5,teal,'bold')
label(f,.035,.112,'Dashes mean insufficient history or missing positions. Stampa lacks two years. The two Swiss points below it detached locally.',10.5,grey)
label(f,.035,.066,'Vajont has only irregular published speeds. See collapse.csv for those, other tracks, unadjusted speeds and the rolling alarm reference.',10.5,grey)
save(f,'speeds')
z=pd.read_csv('pulses.csv')
parts=[(s,k,v) for (s,k),v in z.groupby(['site','method']) if len(v)>=10 and k!='unanimous']
parts.sort(key=lambda x:({'agreement':0,'register':1}.get(x[1],2),x[0]))
f,axes=plt.subplots(4,3,figsize=(13.5,11.7));f.subplots_adjust(left=.06,right=.97,top=.85,bottom=.085,hspace=.63,wspace=.22)
label(f,.055,.955,'How often did a pulse set a new record?',22,ink,'bold')
label(f,.055,.912,'Each point adds one pulse that subsided. The shaded band covers the central 95% of counts expected from independent, identical draws.',11,grey)
for ax,(s,k,g) in zip(axes.flat,parts):
    n=len(g);x=g.n.to_numpy();high=g.records.iloc[-1]>g.hi.iloc[-1]
    col=red if high else teal
    ax.fill_between(x,g.lo.to_numpy(),g.hi.to_numpy(),color=light,step='post')
    ax.plot(x,g.H,color=grey,lw=1.5,ls='--')
    ax.step(x,g.records,color=col,where='post',lw=2.2)
    ax.scatter([n],[g.records.iloc[-1]],s=31,color=col,zorder=4)
    name={'agreement':'agreement','register':'old register'}.get(k,k.split('_')[0] if not k.startswith('crack') else k.replace('_',' '))
    ax.set_title(s.replace('Laengenschnee','Längenschnee')+'  ·  '+name,loc='left',fontsize=10)
    ax.set_xlim(.7,n+1);ax.set_ylim(0,10)
    ax.set_xticks([1,*range(5,n-2,5),n]);ax.set_yticks([0,3,6,9])
    ax.text(.97,.9,f'{int(g.records.iloc[-1])} in {n}',ha='right',transform=ax.transAxes,color=col,weight='bold')
ax=axes.flat[-1];ax.axis('off')
for y,s,col in [(.87,'Observed count',teal),(.65,'Ends above the band',red),(.43,'Dashed line = expected count',grey),(.12,'Rows may share a slope.',ink)]:
    ax.text(0,y,s,transform=ax.transAxes,color=col,weight='bold',size=11)
f.supylabel('New records so far',x=.008,size=11);f.supxlabel('Pulses in time order',y=.033,size=11)
save(f,'records')
cv=pd.read_csv('curves.csv.gz');po=pd.read_csv('pooled_curves.csv.gz')
ss=pd.read_csv('sites.csv').query('analysis=="daily" and case=="major" and pool=="with"')
su=pd.read_csv('summary.csv').query('analysis=="daily" and case=="major"')
f,axes=plt.subplots(2,2,figsize=(13,9.6));f.subplots_adjust(left=.08,right=.96,top=.82,bottom=.14,hspace=.43,wspace=.2)
label(f,.05,.947,'How much warning came with each false-alarm rate?',20,ink,'bold')
label(f,.05,.898,'Dots show all distinct outcomes of fixed thresholds on these data. The bottom panels average over sites and count missed events as zero days.',10.5,grey)
for i,(ax,title) in enumerate(zip(axes.flat,['Preonzo','Veslemannen','All 20 sites','19 sites without Preonzo'])):
    pool='with' if i==2 else 'without'
    if i<2:
        v=cv[cv.site==title];b=ss[ss.site==title];y='event_days';x='rate'
    else:
        v=po[po.pool==pool].copy();b=su[su.pool==pool].copy();v['event_days']=v.major_days/(2 if i==2 else 1);b['event_days']=b.days/b.N;x='mean_far'
        v=v[v.rate_major<=.9]
    for r,col,marker in [('C',blue,'o'),('F',red,'+')]:
        u=v[v.rule==r].drop_duplicates(['rate_major','event_days'])
        ax.scatter(u.rate_major,u.event_days,color=col,marker=marker,s=26 if r=='C' else 47,alpha=.68,label=r)
    for r,sym in [('B1','v'),('B2','^'),('B1.5','D')]:
        w=b[b.rule==r]
        ax.scatter(w[x],w.event_days,marker=sym,color=teal if r=='B1.5' else 'white',edgecolors=teal,linewidths=1.7,s=70,zorder=6,label=r)
    ax.set_title(title,loc='left',size=13)
    ax.set_axisbelow(True);ax.grid(axis='y',color=light);ax.set_ylim(-7,95);ax.set_yticks([0,30,60,90])
    if i>=2:ax.set_xlim(-.025,.91)
    if i%2==0:ax.set_ylabel('Days of warning' if i==0 else 'Mean days per collapse')
    if i>=2:ax.set_xlabel('False starts per eligible year')
axes.flat[0].legend(ncol=5,loc='upper right',frameon=False,fontsize=9,handletextpad=.25,columnspacing=1.2)
label(f,.06,.055,'The lower panels show rates up to 0.9. Full curves include every site in curves.csv.gz. Thresholds fitted on other sites are in fits.csv.',10,grey)
save(f,'tradeoffs')
