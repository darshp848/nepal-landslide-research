
import os,sys,json,pickle,numpy as np,pandas as pd
sys.path.insert(0,'./work/fc/code'); import fc_core as F
exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read()) if os.environ.get("CS_PLUGINS") else None
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.patches import Patch
P=F.P; T=F.TAG; OUT=P+T+'fig/'; os.makedirs(OUT,exist_ok=True)
G,ids=F.grid(); R=pd.read_pickle(P+T+'res/units_full.pkl')
C={'moving':'#D55E00','no motion above X':'#0072B2','searched, not measurable':'#C9A9C9','not observable':'#4D4D4D','not yet examined':'#F0E442'}
def maps():
    h=np.zeros((F.HH,F.WW),'f4')
    for f in ('085A_06253_131313','085A_06053_131313'): q=F.geom(f)['hgt']; h=np.where(h==0,q,h)
    gy,gx=np.gradient(h); sh=np.clip(.75-(gx-gy)/500,.35,1)
    fig,ax=plt.subplots(2,1,figsize=(7.2,7.4),sharex=True,layout='constrained')
    for a,col,ti in ((ax[0],'old_state','Before: most of the high ground had never been searched'),(ax[1],'new_state','After: this search')):
        s=R[col].replace(dict(not_yet_examined='not yet examined',no_motion_above_limit='no motion above X',not_observable='not observable')).values.astype(object)
        if col=='old_state': s[(R.old_state=='not_yet_examined').values&~R.old_was_unsearched.values]='searched, not measurable'
        im=np.repeat(sh[...,None],3,2)*.35+.62; im=np.clip(im,0,1); lut=np.zeros((len(ids)+1,3)); 
        from matplotlib.colors import to_rgb
        lut[1:]=[to_rgb(C[x]) for x in s]; k=G>0; im[k]=lut[G[k]]*(.55+.45*sh[k][:,None]); a.imshow(im,extent=[F.W0,F.W0+F.WW*F.ST,F.N0-F.HH*F.ST,F.N0],aspect=1/np.cos(np.radians(28.3)),interpolation='nearest'); a.set_title(ti); a.set_ylabel('Latitude (°N)')
        ar=R.groupby(s).area_km2.sum()/R.area_km2.sum(); a.legend(handles=[Patch(color=C[x],label=f'{x} ({100*ar.get(x,0):.0f} %)') for x in C if ar.get(x,0)>0],loc='upper center',bbox_to_anchor=(.5,-.1 if col=='new_state' else -.02),ncols=3,frameon=False)
    ax[1].set_xlabel('Longitude (°E)',labelpad=2); fig.savefig(OUT+'fig1_before_after.png',dpi=250); return fig

def fig_tests():
    S=json.load(open(P+'res/summary.json')); H=json.load(open(P+'res/posthoc.json')); D=pd.read_pickle(P+'res/change.pkl'); fig,ax=plt.subplots(1,2,figsize=(7.2,3.0),layout='constrained')
    a=ax[0]; rows=[('Flagged up to 2019',S['repeat_main'],'share','share_ci','#D55E00','o'),('Matched units,\nnot flagged',S['repeat_main'],'matched_share','matched_ci','#0072B2','s'),('Reversed-sign\n(false) finds',S['repeat_reversed'],'share','share_ci','#4D4D4D','D')]
    for i,(l,q,k,c,col,mk) in enumerate(rows): v=100*q[k]; e=100*np.array(q[c]); a.errorbar(v,-i,xerr=[[v-e[0]],[e[1]-v]],fmt=mk,color=col,capsize=3); a.text(e[1]+3,-i,f'{v:.0f} %',va='center',fontsize=8)
    a.axvline(50,color='.6',lw=.8,ls='--'); a.text(51,.42,'mark: 50 %',fontsize=7,color='#6B6B6B',va='center'); a.set_yticks([0,-1,-2],[r[0] for r in rows]); a.set_ylim(-2.6,.65); a.set_xlim(0,100); a.set_xlabel('Flagged (again) from 2020 on (% of units)'); a.set_title('Finds repeat in later years')
    a=ax[1]; lab=['Downslope is away\nfrom the satellite','Downslope is towards\nthe satellite']; dn=[100*H['away']['down'],100*H['towards']['share']]; up=[100*H['away']['up'],0.]
    for i in (0,1):
        a.plot([0,dn[i]],[-i+.12]*2,color='#D55E00',lw=1); a.plot(dn[i],-i+.12,'o',color='#D55E00',label='looks downslope' if i==0 else None); a.plot([0,up[i]],[-i-.12]*2,color='#4D4D4D',lw=1); a.plot(up[i],-i-.12,'D',color='#4D4D4D',label='looks uphill (false)' if i==0 else None); a.text(dn[i]+.08,-i+.12,f'{dn[i]:.1f} %',va='center',fontsize=8); a.text(up[i]+.08,-i-.12,f'{up[i]:.2f} %' if up[i] else '0',va='center',fontsize=8)
    a.set_yticks([0,-1],[f"{l}\n({H[k]['km2']:,} km²)" for l,k in zip(lab,('away','towards'))]); a.set_ylim(-1.5,.85); a.set_xlim(-.05,2.8); a.set_xlabel('Searched ground flagged (%)'); a.set_title('Downslope in both senses of view'); a.legend(loc='upper right')
    for q,l in zip(ax,'ab'): panel_letter(q,l,dx=-.42)
    fig.savefig(OUT+'fig2_is_it_real.png'); check_figure(fig,OUT+'fig2_is_it_real.png',final_width_in=7.2,min_pt=7)
def fig_speed():
    D=pd.read_pickle(P+'res/change.pkl'); PL=pd.read_csv(P+'res/planted_rows.csv'); PL=PL[PL.meas>=.5]; fig,ax=plt.subplots(1,2,figsize=(7.2,3.2),layout='constrained')
    a=ax[0]; 
    for A,c,mk in ((1.,'#0072B2','s'),(.5,'#009E73','o'),(.1,'#CC79A7','^')): q=PL[PL.A==A].groupby('v')['all'].mean()*100; a.plot(q.index,q.values,'-',marker=mk,color=c,label=f'{A:g} km²')
    a.axhline(80,color='.6',lw=.8,ls='--'); a.set_xscale('log'); a.set_xticks([3,5,10,20,50],['3','5','10','20','50']); a.minorticks_off(); a.set_ylim(0,106); a.set_xlabel('Planted downslope speed (cm/yr)'); a.set_ylabel('Found (%)'); a.set_title('Which planted motion is found'); a.legend(title='Moving area',loc='lower right')
    a=ax[1]; x,y=D.speed_p1_cm_per_yr.clip(.3),D.speed_p2_cm_per_yr.clip(.3); z=D.z; o=abs(z)<=2; a.plot(x[o],y[o],'.',color='.55',ms=4,label=f'no clear change ({o.sum()})'); a.plot(x[z<-2],y[z<-2],'v',color='#0072B2',ms=5,label=f'slower ({(z<-2).sum()})'); a.plot(x[z>2],y[z>2],'^',color='#D55E00',ms=5,label=f'faster ({(z>2).sum()})'); a.plot([.3,90],[.3,90],color='.4',lw=.8); a.set_xscale('log'); a.set_yscale('log'); t=[1,2,5,10,20,50]; a.set_xticks(t,map(str,t)); a.set_yticks(t,map(str,t)); a.minorticks_off(); a.set_xlim(.8,95); a.set_ylim(.8,95); a.set_xlabel('Speed up to 2019 (cm/yr)'); a.set_ylabel('Speed from 2020 on (cm/yr)'); a.set_title('Speeds hardly changed'); a.legend(loc='upper left'); print('below axis',int(((D.speed_p1_cm_per_yr<.8)|(D.speed_p2_cm_per_yr<.8)).sum()))
    for q,l in zip(ax,'ab'): panel_letter(q,l)
    fig.savefig(OUT+'fig3_speeds.png'); check_figure(fig,OUT+'fig3_speeds.png',final_width_in=7.2,min_pt=7)

if __name__=='__main__':
    apply_figure_style(); w=sys.argv[1]
    if w=='1': f=maps(); check_figure(f,OUT+'fig1_before_after.png',final_width_in=7.2,min_pt=7)
    if w=='2': fig_tests()
    if w=='3': fig_speed()
