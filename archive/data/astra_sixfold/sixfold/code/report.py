from data import *
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
a=pd.read_csv(O/'scores.csv')
x=a.query("level==6 and variant=='primary'").set_index('place')
c=x.reindex(S.index).copy()
for f,h in [('panel','panel'),('kind','kind'),('size_m3','m3'),('origin','origin'),('event','event_or_end')]:c[f]=S[h]
c['status']=np.select([c.panel=='short',c.panel=='sparse',c.panel=='unlinked',c.warn7.notna(),c.event!='-'],['insufficient history','step >30 days','no matching block','judged','no valid week decision'],'comparison time')
c['size_group']=pd.cut(pd.to_numeric(c.size_m3.str.replace('~','').str.split('-').str[0],errors='coerce'),[0,1e5,1e6,np.inf],right=False,labels=['<100k','100k to <1M','1M+'])
c.to_csv(O/'cases.csv',float_format='%.9g')
r=c.query("panel=='new' and warn7==warn7")
u=c[c.panel=='control']
def interval(h,n):
 z=1.959964;p=h/n;w=1+z*z/n
 ctr=(p+z*z/(2*n))/w;d=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/w
 return ctr-d,ctr+d
rows=[]
def split(f,k,d):
 n=len(d);h=int(d.warn7.sum())
 if n:lo,hi=interval(h,n)
 else:lo=hi=np.nan
 rows.append(dict(group=f,stratum=k,n=n,week=h,share=h/n if n else np.nan,lo=lo,hi=hi,one_day=d.warn1.sum()))
for f in ['kind','origin','speedup_group','size_group','method','floored']:
 for k,d in r.groupby(f,observed=True):split(f,k,d)
split('kind','ice',r.iloc[:0]);split('kind','loess',r.iloc[:0])
for k,d in [('primary',r),('>=42 days',r[r.support_week>=42]),('outside snapshots',r.drop(['Stampa','Vajont'])),('outside prior names',r.drop(['Stampa','Vajont','Brienz','Maoxian','MudGreek','LaSaxe'])),('no decision as miss',c[c.panel=='new'].fillna({'warn7':0,'warn1':0})),('all new 52 + Stampa, even short as misses',c[c.panel.isin(['new','short','sparse'])].fillna({'warn7':0,'warn1':0})),('including Njintout',c[c.panel.isin(['new','exploratory'])&c.warn7.notna()]),('daily only',r[S.loc[r.index].step==1]),('previous two',c[c.panel=='old']),('previous blocks',c[c.panel=='local'])]:split('cohort',k,d)
pd.DataFrame(rows).to_csv(O/'splits.csv',index=False,float_format='%.6g')
def summary(n):
 time=n[n.years>0]
 return dict(slopes=len(time),years=time.years.sum(),starts=time.false_starts.sum(),mean_rate=time.per_year.mean(),median_rate=time.per_year.median(),pooled=time.false_starts.sum()/time.years.sum() if len(time) else np.nan,week=n.warn7.sum(),one=n.warn1.sum(),judged=n.warn7.count())
s=[]
for (var,l,p),d in a.groupby(['variant','level','panel']):
 s.append(dict(variant=var,level=l,panel=p,**summary(d)))
s.append(dict(variant='add_glaciers',level=6,panel='control',**summary(x[x.panel.isin(['control','glacier'])])))
s.append(dict(variant='rock_only',level=6,panel='control',**summary(u[u.kind=='rock'])))
s.append(dict(variant='exclude_highest_rate',level=6,panel='control',**summary(u.drop(u.per_year.idxmax()))))
pd.DataFrame(s).to_csv(O/'summary.csv',index=False,float_format='%.8g')
vis=[]
for d in (6,12,24):
 for sigma in (5,10):
  factor=365.25/(.7*d);diff=np.sqrt(2)*sigma
  vis.append(dict(days=d,sigma_mm=sigma,difference_sd_mm=diff,usual_one_sigma=diff*factor/6,usual_two_sigma=2*diff*factor/6,usual_excess_2sigma=2*diff*factor/5,usual_S6_floor=diff*factor,usual_C_upper=14*factor/6,usual_L_upper=60*factor/6))
pd.DataFrame(vis).to_csv(O/'visibility.csv',index=False,float_format='%.7g')
# Main plot, fixed order by lead, no zero assigned to misses.
d=pd.concat([r.sort_values(['lead7','lead1'],ascending=False),x[x.panel=='old'],x[x.panel=='local'],x[x.panel=='exploratory']])
names=dict(MudGreek='Mud Creek',LaSaxe='Mont de La Saxe',Vajont='Vajont',Galterengraben='Galterengraben',CopperOpenPit='Copper open pit',Maoxian='Maoxian / Xinmo',MtBeni='Mt Beni',NevisBluff='Nevis Bluff',Laengenschnee='Längenschnee')
navy='#172E42';teal='#08736C';red='#BB511E';mute='#526578'
fig=plt.figure(figsize=(9,10.4),facecolor='white')
fig.text(.055,.955,'Sixfold warnings before collapse',fontsize=21,weight='bold',color=navy)
fig.text(.055,.92,'9 of 17 new cases gave at least a week. One more first rang three days ahead.',fontsize=11,color=mute)
ax=fig.add_axes([.32,.116,.604,.745])
y=np.arange(len(d),dtype=float);y[17:]+=1.25;y[19:]+=1.15;y[21:]+=1.15
ax.set_ylim(y[-1]+.65,-.68);ax.set_xlim(93,-7)
ax.axvspan(90,7,color='#ECF6F4');ax.axvspan(7,0,color='#FEF2E9')
ax.axvline(7,lw=1,color=red,ls='--');ax.set_xticks([90,75,60,45,30,15,7,0]);ax.xaxis.tick_top()
ax.tick_params(axis='both',length=0,labelsize=9,colors=mute,pad=6)
ax.set_yticks([]);ax.grid(axis='x',color='#B3C5CA',alpha=.48,lw=.65)
for sp in ax.spines.values():sp.set_visible(False)
for j,txt in [(0,'NEW COLLAPSES'),(17,'ORIGINAL PAIR'),(19,'LOCAL BLOCKS'),(21,'GRID CHECK')]:
 ax.text(-.44,y[j]-.86,txt,transform=ax.get_yaxis_transform(),fontsize=9,weight='bold',color=mute)
for j,((k,b),h) in enumerate(zip(d.iterrows(),y)):
 hit=b.warn7==1;v=b.lead1;col=teal if hit else red
 ax.text(-.44,h,names.get(k,k),ha='left',va='center',transform=ax.get_yaxis_transform(),fontsize=10,color=navy)
 if pd.notna(v):
  ax.plot([0,v],[h,h],lw=1.5,color=col,alpha=.6);ax.scatter(v,h,s=47,color=col,zorder=5)
  ax.text(v+2.1,h,str(int(v)),ha='right',va='center',fontsize=9.5,color=col,weight='bold')
 else:ax.text(11,h,'No new start',va='center',ha='right',fontsize=9.2,color=mute)
ax.text(.45,1.052,'Days before collapse',ha='center',transform=ax.transAxes,fontsize=10,color=navy,weight='bold')
fig.text(.055,.065,'Green marks the 90–7 day window. Orange marks later warnings. Only the top group counts.',color=navy,fontsize=9.5)
fig.text(.055,.042,'First new start through the previous day. An alarm carried in from earlier earns no credit.',color=mute,fontsize=9.5)
fig.savefig(O/'lead_time.png',dpi=200)
