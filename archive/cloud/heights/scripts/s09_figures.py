"""Step 9: the three figures, from tables/. Plain matplotlib."""
import json, os, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import stats
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
plt.rcParams.update({'font.size':10,'axes.titlesize':10,'axes.labelsize':10,'legend.fontsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'axes.titlelocation':'left','savefig.dpi':400,'savefig.bbox':'tight'})
D=pd.read_csv('tables/proof_planted.csv'); j=json.load(open('tables/summary.json')); A=pd.read_csv('tables/scores_all_footprints.csv'); X=pd.read_csv('tables/cases.csv')
grey='#6B6B6B'; n_=lambda v: f'{v:,}'.replace(',',' ')
def fig1():
    rec=lambda g,s,k: tuple(int(D[(D.ground==g)&(D['size']==s)][k+e].sum()) for e in('_hit','_n'))
    fig,ax=plt.subplots(1,2,figsize=(7.1,3.5),gridspec_kw=dict(width_ratios=[2.2,1.2]),layout='constrained',sharey=True)
    for i,(g,s) in enumerate((('rock',300),('rock',150),('ice',300),('ice',150))):
        c='#8C4A00' if g=='rock' else '#0B6FA4'; st=dict(color=c,marker='o' if s==300 else 's',mfc=c if s==300 else 'white',lw=1.2,ms=5)
        v=[rec(g,s,k) for k in('height1','height2','height5')]; p=np.array([100*a/b for a,b in v]); ci=np.array([stats.binomtest(a,b).proportion_ci(method='wilson') for a,b in v])*100
        ax[0].errorbar(np.arange(3)+(i-1.5)*.13,p,yerr=[p-ci[:,0],ci[:,1]-p],ls='-' if s==300 else '--',label=f"{'ice-free' if g=='rock' else 'ice-covered'}, {s} m slope",**st)
        a,b=rec(g,s,'shift3'); q=stats.binomtest(a,b).proportion_ci(method='wilson'); ax[1].errorbar([i],[100*a/b],yerr=[[100*(a/b-q[0])],[100*(q[1]-a/b)]],**st)
    ax[0].set_xticks([0,1,2],['1 m','2 m','5 m']); ax[0].set(xlabel='Planted loss above and gain below',ylabel='Planted changes found (%)',ylim=(-3,104),xlim=(-.45,2.45),title='Height change: 5 m is mostly found')
    ax[1].set_xticks(range(4),['300 m','150 m','300 m','150 m']); ax[1].set(xlabel='ice-free      ice-covered',xlim=(-.6,3.6),title='3 m slide: mostly missed')
    for a in ax: a.axhline(50,color=grey,lw=.8,ls=':',zorder=0)
    ax[1].text(3.55,51.5,'half',ha='right',va='bottom',fontsize=9,color=grey); fig.legend(*ax[0].get_legend_handles_labels(),loc='outside lower center',ncols=2)
    fig.savefig('fig1_planted_test.png'); return fig
def fig2():
    ok=A[A.height_state!='not measurable']; n=ok[ok.failed==0].groupby('case').size(); us=[c for c in ok[ok.failed==1].case if n.get(c,0)>=50]; U=ok[ok.case.isin(us)]; F=U[U.failed==1]; L=U[U.failed==0]
    lim=16; c=lambda s: np.clip(s,-lim,lim); fig,ax=plt.subplots(figsize=(5.4,5.0),layout='constrained')
    ax.fill_between([-lim-1,0],0,lim+1,color='#F3E3D3',lw=0,zorder=0)
    ax.scatter(c(L.upper_change_m),c(L.lower_change_m),s=5,color='#A8A8A8',alpha=.45,lw=0,label=f'like slopes that stayed up ({n_(len(L))})')
    q=F[F.height_state!='seen and moving']; ax.scatter(c(q.upper_change_m),c(q.lower_change_m),s=30,facecolor='white',edgecolor='#0B4F78',lw=1.3,label=f'failed slopes, no sign ({len(q)})',zorder=3)
    q=F[F.height_state=='seen and moving']; ax.scatter(c(q.upper_change_m),c(q.lower_change_m),s=60,marker='D',color='#B8430B',edgecolor='white',lw=.8,label=f'failed slopes with the sign ({len(q)})',zorder=4)
    T=dict(hitardalur_2018=('Hítardalur 2018',(-4.2,11.9)),stelias_175=('Saint Elias 175',(-9.2,9.4)),stelias_209=('Saint Elias 209',(-12.9,7.6)))
    for _,r in q.iterrows(): t,o=T[r.case]; ax.annotate(t,(r.upper_change_m,r.lower_change_m),xytext=o,fontsize=9,ha='center',arrowprops=dict(arrowstyle='-',lw=.7,color=grey,shrinkB=4),bbox=dict(fc='#F3E3D3',ec='none',pad=.8),zorder=5)
    ax.axhline(0,color=grey,lw=.7,zorder=1); ax.axvline(0,color=grey,lw=.7,zorder=1); ax.text(-lim,lim-.2,'loss above,\ngain below',va='top',fontsize=9)
    far=lambda q: int(((q.upper_change_m.abs()>lim)|(q.lower_change_m.abs()>lim)).sum())
    ax.set(xlim=(-lim-1,lim+1),ylim=(-lim-1,lim+1),xlabel=f'Mean height change of the upper third (m)\nChanges beyond 16 m sit at the edge: {far(F)} failed, {far(L)} like slopes',ylabel='Mean height change of the lower third (m)',title='Three of 39 failed slopes show the sign; chance gives 1.6'); fig.legend(loc='outside lower center',ncols=2)
    fig.savefig('fig2_height_change.png'); return fig
def fig3():
    fig,ax=plt.subplots(1,2,figsize=(6.6,4.1),gridspec_kw=dict(width_ratios=[1.1,1]),layout='constrained')
    st=['seen and moving','seen and quiet','not measurable']; cs=['#B8430B','#7FA9C4','#E2E2E2']; hs=['','','////']
    for i,(w,k,l) in enumerate([('height','failed_states','Height:\nfailed (78)'),('height','like_states','Height: like\nslopes (8 372)'),('shift','failed_states','Slide:\nfailed (78)'),('shift','like_states','Slide: like\nslopes (8 372)')]):
        v=j[w]['all'][k]; n=sum(v.values()); x=0
        for s,c,h in zip(st,cs,hs):
            p=100*v.get(s,0)/n; ax[0].barh(3-i,p,left=x,color=c,hatch=h,edgecolor='#8A8A8A' if h else c,lw=.5,height=.56,label=s if i==0 else None); big=p>6
            ax[0].text(x+p/2 if big else 1.2,3-i+(0 if big else .42),n_(v.get(s,0)),ha='center' if big else 'left',va='center',fontsize=9,bbox=dict(fc='white',ec='none',pad=1) if h else None); x+=p
        ax[0].set_yticks([3,2,1,0][:i+1],([] if i==0 else ax[0]._labs)+[l]); ax[0]._labs=([] if i==0 else ax[0]._labs)+[l]
    ax[0].set(xlim=(0,100),ylim=(-.5,3.7),xlabel='Share of slopes (%)',title='Nearly half could not be measured')
    yt=[]; R=[('height','all','odds_ratio','Height sign, all'),('height','ice or ice-and-rock','odds_ratio','Height, ice or ice-and-rock'),('height','deep rock slide','odds_ratio','Height, deep rock slides'),('shift','all','odds_ratio','Slide sign, all'),('height','all','not_measurable','Height not measurable')]
    for i,(w,g,k,l) in enumerate(R):
        o=j[w][g][k]; y=len(R)-1-i; c='#0B4F78' if k=='odds_ratio' else grey; ax[1].plot([o['lo'],o['hi']],[y,y],color=c,lw=1.6); ax[1].plot(o['odds_ratio'],y,marker='o' if k=='odds_ratio' else 's',color=c,ms=6); yt.append(f"{l}\n{o['failed_yes']} of {o['failed_n']} failed")
    ax[1].set_yticks(range(len(R))[::-1],yt); ax[1].set_xscale('log'); ax[1].set_xticks([.2,1,5,20,100],['0.2','1','5','20','100']); ax[1].minorticks_off(); ax[1].axvline(1,color=grey,lw=.8,ls=':',zorder=0)
    ax[1].set(xlim=(.15,200),ylim=(-.5,4.5),xlabel='Odds ratio (95 % interval)',title='No clear difference overall'); fig.legend(*ax[0].get_legend_handles_labels(),loc='outside lower center',ncols=3)
    fig.savefig('fig3_states_odds.png'); return fig
if __name__=='__main__': fig1(); fig2(); fig3()
