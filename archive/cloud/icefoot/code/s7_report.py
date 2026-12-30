"""s7: diagnostic around the collapse, final case table and the three figures. Written after the tests; decides nothing.
The report's three figures were drawn in a separate step with a style helper. The drawing lines below are the same marks, titles and labels with plain matplotlib settings, so fonts and spacing differ slightly. Usage: python s7_report.py <output folder>"""
import sys; sys.path.insert(0,'./work/icefoot/code')
from icelib import *; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT=pathlib.Path(sys.argv[1]); OUT.mkdir(exist_ok=True); S=W/'out'; plt.rcParams.update({'font.size':9,'axes.labelsize':11,'axes.titlesize':11,'axes.titlelocation':'left','axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':400,'savefig.bbox':'tight'})
A=pd.read_csv(TB/'testA_cases.csv'); ca=pd.read_parquet(S/'cases.parquet'); lk=pd.read_parquet(S/'likes.parquet').reset_index(drop=True); ml=lk[(lk.below>=.5)&lk.owner.isin(A.id)&lk.loss.notna()]
c=pd.read_parquet(S/'profile_cases.parquet').rename(columns={'id':'owner'}).set_index('owner'); l=pd.read_parquet(S/'profile_likes.parquet'); l['below']=lk.below.values; m=l[(l.below>=.5)&l.owner.isin(A.id)].groupby('owner').mean(numeric_only=True); c=c.loc[A.id]; rng=np.random.default_rng(1); rows=[]
for k in ('ice','deb'):
    for d in range(-6,7,2):
        n=f'{k}{d:+d}'; x=(c[n]-m[n].reindex(c.index)).dropna(); b=[x.sample(len(x),replace=True,random_state=int(s)).mean() for s in rng.integers(0,1e9,500)]; rows.append(dict(kind=k,step=d,n=len(x),collapse=c.loc[x.index,n].mean(),like=m.loc[x.index,n].mean(),diff=x.mean(),lo=np.percentile(b,2.5),hi=np.percentile(b,97.5)))
P=pd.DataFrame(rows); P.to_csv(OUT/'profile_around_collapse.csv',index=False); D_=c.drop(columns='region')-m.reindex(c.index)[[k for k in c.columns if k!='region']]
for a,b in (('ice-2','ice+0'),('ice+0','ice+2')):
    x=(D_[b]-D_[a]).dropna(); z=[x.sample(len(x),replace=True,random_state=i).mean() for i in range(2000)]; print('change in ice share against like slopes, points',a,b,len(x),round(100*x.mean(),2),np.round(100*np.percentile(z,[2.5,97.5]),2))
C=pd.read_csv(FZ/'cases.csv'); K=pd.read_csv(PK/'cases.csv'); h=K[K.region=='HMA'][['region','id','lon','lat','year','first','last','area_km2']].assign(reason='outside the three Alaskan surveys')
C=C.merge(ca[['id','loss','gain','ice_a','ice_b','below','passed','loss20','self','loss_back2']],on='id',how='left').merge(A[['id','rank','like_mean','n']].rename(columns={'n':'like_slopes_kept','like_mean':'loss_of_like_slopes'}),on='id',how='left')
C['reason']=np.where(C.reason=='used',np.where(C['rank'].notna(),'main analysis',np.where(C.below<.5,'apart: ice covers under half of the ground below the foot',np.where(C.below.notna(),'too few like slopes left with enough ice below the foot','missing: ground below the foot could not be measured'))),C.reason); C['meets_strict_date_rule']=(C.reason=='main analysis')&C.strict
cols=['region','id','lon','lat','first','last','area_km2','slope','reason','meets_strict_date_rule','y_start','y_last','fd','ice_a','ice_b','loss','gain','below','passed','loss20','self','loss_back2','rank','loss_of_like_slopes','like_slopes_kept']; pd.concat([C[cols],h],ignore_index=True).round(4).to_csv(OUT/'case_table.csv',index=False)
R_=pd.read_csv(TB/'testA.csv'); g=lambda s:R_[R_.what.str.startswith(s)].iloc[0]; J=json.load(open(TB/'summary.json')); lim=J['smallest_retreat']*100
# figure 1
rows=[('Main result, label years\ntaken at their word (136)','PRIMARY'),('Last outline moved two years\nfurther back (136)','variant: one outline further'),('Growth of ice subtracted (136)','variant: loss minus gain'),('Heights surely older than\nthe collapse (58)','CHECK'),('Only outlines truly made\nbefore the collapse (5)','STRICT')]
fig,ax=plt.subplots(figsize=(6.4,4));y=np.arange(len(rows))[::-1]
for i,(n,k) in zip(y,rows):
    r=g(k);col='#185FA5' if k!='STRICT' else '#B4420E';ax.plot([r.lo,r.hi],[i,i],c=col,lw=2);ax.plot(r.mean_rank,i,'o' if k!='STRICT' else 'D',c=col,ms=8)
ax.axvline(.5,c='#6B6B6B',ls='--',lw=1);ax.set_yticks(y,[n for n,_ in rows]);ax.set_ylim(-.6,4.8);ax.set_xlim(.2,.92);ax.text(.493,4.62,'luck',ha='right',va='center',color='#6B6B6B',fontsize=10);ax.set_xlabel('Average rank for ice lost at the foot (1 = most of its group)');ax.set_title('Outlines hint at more ice loss,\nbut only five cases meet the date rule')
fig.savefig(OUT/'fig1_rank.png');plt.close(fig)
# figure 2
q=P[P.kind=='ice'];fig,ax=plt.subplots(figsize=(6.4,4));ax.fill_between(q.step,q.lo*100,q.hi*100,color='#185FA5',alpha=.18,lw=0);ax.plot(q.step,q['diff']*100,'-o',c='#185FA5',lw=2,ms=6);ax.axhline(0,c='#6B6B6B',lw=1,ls='--');ax.axvspan(.12,1.88,color='#B4420E',alpha=.15,lw=0);ax.set_ylim(-10.5,3.6);ax.text(1,1.2,'collapse',ha='center',color='#8A330B',fontsize=10);ax.text(-6,.45,'like slopes',color='#5E5E5E',fontsize=10);ax.set_xlabel('Label year of the outline, counted from the last one before the collapse');ax.set_ylabel('Ice in the foot zone,\ncollapses minus like slopes (points)');ax.set_xticks(range(-6,7,2));ax.set_title('Right after a collapse the outlines show less ice:\nfresh rock can pass for lost ice')
fig.savefig(OUT/'fig2_around.png');plt.close(fig)
# figure 3
seen=J['share_above']*100;x=np.linspace(0,.3,301);fig,ax=plt.subplots(figsize=(6.4,4));ax.plot(x*100,[(A.value>v).mean()*100 for v in x],c='#185FA5',lw=2.4);ax.plot(x*100,[(ml.loss>v).mean()*100 for v in x],c='#6B6B6B',lw=1.8,ls=(0,(4,2)));ax.axvline(lim,c='#B4420E',lw=1.2);ax.plot(lim,seen,'o',c='#185FA5',ms=8);ax.plot([lim-.9,lim+.9],[30,30],c='#B4420E',lw=2.5)
ax.text(lim+.5,88,f'smallest retreat the\noutlines can resolve: {lim:.1f} %',color='#8A330B',fontsize=10,va='center');ax.text(lim+1.2,31,'30 % needed',color='#8A330B',fontsize=10,va='center');ax.text(9.2,21.5,f'collapses: {seen:.0f} %',color='#185FA5',fontsize=10);ax.text(1.2,9,'like slopes',color='#5E5E5E',fontsize=10);ax.set_ylim(0,100);ax.set_xlim(0,30);ax.set_xlabel('Ice lost at the foot in about ten years (% of the foot zone)');ax.set_ylabel('Slopes with more loss than this (%)');ax.set_title('Too few feet lost enough ice to be seen')
fig.savefig(OUT/'fig3_visible.png');plt.close(fig)
