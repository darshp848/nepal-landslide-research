"""Three figures. Styling helpers are optional; plain matplotlib is used if they are absent."""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
try: exec(open(os.environ['CS_PLUGINS']+'/claude-science/skills/sci-core-figure-style/kernel.py','rb').read())
except (KeyError,OSError): apply_figure_style=lambda **k:None; check_figure=lambda *a,**k:None
import s08_extra as s8, s06_check2026 as k6
from s05_score import avail
O=os.environ.get('FIGDIR','.'); X=json.load(open(R+'/data/extra.json')); S=json.load(open(R+'/data/score.json'))['settlements']; Q=json.load(open(R+'/data/summary.json'))
BL,OR,GR='#1F5FA8','#C8501E','#6B6B6B'
def fig_map():
    i=3; s=C['settlements'][i]; g=pickle.load(open(R+'/data/ground_%02d.pkl'%i,'rb')); T=window(s)[2]; xy=pickle.load(open(R+'/data/model.pkl','rb'))[i]['xy']; road,brd,ev,aoi=k6.emsr(); E=unary_union([q for k,q in ev]); A=unary_union([q for k,q in aoi])
    em=rasterize([(E,1)],(NY,NX),transform=T).astype(bool); ar=rasterize([(A,1)],(NY,NX),transform=T).astype(bool); fz=em|g['Z'][10][0]; buf=ndimage.binary_dilation(fz,iterations=2); lb,m=ndimage.label(~buf&ar|(~buf&(g['hand']>=32)),np.ones((3,3))); sz=np.bincount(lb.ravel()); sf=np.isin(lb,np.flatnonzero(sz>=100)[1:] if (sz[0]>=100) else np.flatnonzero(sz>=100))
    net=g['net']; zc=em.ravel()[net['cell']]; low=zc[net['src']]|zc[net['adj']]; fl=(net['cross']|(2*low).astype('u1')).astype('u1'); oka=(g['sl']<=C['a_max_slope_deg'])&~g['riv']; okb=(g['sl']<C['offpath_max_slope_deg'])&~g['riv']; v=avail(s['name'],'alarm3')*60
    def go(ok,K,drop):
        Tc,Xx,B,Tn,XN,BN=solve(g['z'],ok,sf,K,net,fl,drop); net['_X'],net['_B']=XN,BN; return s8.pick(xy,T,g['z'],Tc,Xx,B,Tn if K>=0 else None,net,ok)[0]
    a,c=go(oka,-1,0),go(okb,20,3); cc,rr=(~T)*(xy[:,0],xy[:,1]); inz=em[rr.astype(int),cc.astype(int)]; bad=inz&(a<=v)&~(c<=v); good=inz&(c<=v); print('map: in flooded ground',inz.sum(),'with c',good.sum(),'only straight uphill',bad.sum())
    x0,y0,_=window(s); f,ax=plt.subplots(figsize=(6,6.6)); ls=matplotlib.colors.LightSource(315,45).hillshade(ndimage.gaussian_filter(g['z'],2),dx=10,dy=10,vert_exag=1.2)
    ex=((T.c-x0)/1e3,(T.c-x0)/1e3+6,(T.f-y0)/1e3-6,(T.f-y0)/1e3); ax.imshow(ls,cmap='gray',vmin=-.6,vmax=1.15,extent=ex)
    for p in(E.geoms if hasattr(E,'geoms') else [E]):
        if p.intersects(shapely.box(x0-2e3,y0-2e3,x0+2e3,y0+2e3)): q=(np.array(p.exterior.coords)-[x0,y0])/1e3; ax.fill(q[:,0],q[:,1],color='#7FB2D9',alpha=.55,lw=0)
    u=net['src']<net['adj']; P=(net['xy']-[x0,y0])/1e3; seg=np.stack([P[net['src']],P[net['adj']]],1); LC=matplotlib.collections.LineCollection
    ax.add_collection(LC(seg[u&(fl==0)],colors='#222222',lw=.7)); ax.add_collection(LC(seg[u&(fl>0)],colors='#222222',lw=.7,linestyles=(0,(1,1.6)),alpha=.75)); ax.add_collection(LC(seg[u&(net['cross']>0)],colors='#111111',lw=3.2))
    p=(xy-[x0,y0])/1e3; ax.scatter(*p[good].T,s=5,c=BL,lw=0,zorder=4); ax.scatter(*p[bad].T,s=15,c=OR,marker='^',ec='white',lw=.3,zorder=5)
    ax.set(xlim=(-1.25,1.25),ylim=(-1.55,1.3),xlabel='km east of Betrawati map point',ylabel='km north'); ax.set_aspect('equal'); ax.set_title('Betrawati: who loses the way out when the links\nin the flooded ground are gone')
    h=[Patch(fc='#7FB2D9',alpha=.55,label='Ground covered on 26 Aug 2026'),Line2D([],[],c='#222222',lw=.9,label='Path or road kept'),Line2D([],[],c='#222222',lw=.9,ls=(0,(1,1.6)),label='Path or road removed'),Line2D([],[],c='#111111',lw=3.2,label='River crossing removed'),Line2D([],[],marker='o',ls='',c=BL,ms=3.5,label='Building: way out left (%d)'%good.sum()),Line2D([],[],marker='^',ls='',c=OR,ms=6,label='Building: only straight uphill (%d)'%bad.sum())]
    f.legend(handles=h,loc='upper center',bbox_to_anchor=(.53,.045),ncols=2,fontsize=9); f.text(.13,-.075,'© OpenStreetMap contributors · Overture Maps Foundation · Copernicus DEM ·\nCopernicus EMS (EMSR927)',fontsize=9,color=GR,va='top')
    f.savefig(O+'/fig1_betrawati_map.png'); check_figure(f,O+'/fig1_betrawati_map.png',6,8); plt.close(f)
def fig_out():
    N=[s['name'] for s in C['settlements'] if S[s['name']]['share']['20m_1.0']['n']>=5]; f,ax=plt.subplots(1,2,figsize=(7.4,4.6),sharey=True,layout='constrained')
    for k,(t,d) in enumerate((('Flood 20 m above the river (frozen)',None),('Ground covered on 26 August (added)',X['observed']))):
        for j,n in enumerate(N[::-1]):
            if d is None: q=S[n]; m=q['share']['20m_1.0'];z=m['n']; va,vc,v38=m['a']/z,m['c']/z,q['share38']['20m_1.0']['c']/z; nn=z
            elif n in d: va,vc,v38,nn=d[n]['a'],d[n]['c'],d[n]['c38'],d[n]['n']
            else: ax[k].text(50,j,'no damage outline',ha='center',va='center',fontsize=9,color=GR); continue
            ax[k].plot([100*vc,100*va],[j,j],c='#999999',lw=1,zorder=1); ax[k].plot(100*va,j,'^',c=OR,ms=8,zorder=2); ax[k].plot(100*vc,j,'o',c=BL,ms=6,zorder=3); ax[k].plot(100*v38,j,'o',mfc='white',mec=BL,ms=6,zorder=2.5); ax[k].text(109,j,str(nn),va='center',fontsize=9,color=GR)
        ax[k].set(xlim=(-5,124),xlabel='Buildings out in time (%)',title=t,xticks=[0,25,50,75,100]); ax[k].grid(axis='x',c='#E5E5E5',lw=.6); ax[k].set_axisbelow(True); ax[k].text(109,len(N)-.35,'buildings',fontsize=9,color=GR,ha='center')
    ax[0].set_yticks(range(len(N)),[n+(' *' if S[n]['poor'] else '') for n in N[::-1]]); ax[0].set_ylim(-.6,len(N)-.0)
    f.legend(handles=[Line2D([],[],marker='^',ls='',c=OR,ms=8,label='Straight uphill, 3-min alarm'),Line2D([],[],marker='o',ls='',c=BL,ms=6,label='Flood-safe paths, 3-min alarm'),Line2D([],[],marker='o',ls='',mfc='white',mec=BL,ms=6,label='Flood-safe paths, 38-min alarm')],loc='outside lower center',ncols=3)
    f.savefig(O+'/fig2_out_in_time.png'); check_figure(f,O+'/fig2_out_in_time.png',7.4,8); plt.close(f)
def fig_offpath():
    L=[20,50,100,200]; f,ax=plt.subplots(figsize=(6,4.2)); per=Q['offpath_settlements']
    for n,v in per.items():
        if S[n]['share']['20m_1.0']['n']>=5: ax.plot(L,[100*v[str(l)] for l in L],'-',c='#B8B8B8',lw=1,marker='o',ms=2.5)
    y=[100*Q['offpath'][str(l)][2] for l in L]; ax.plot(L,y,'-s',c=BL,lw=2.4,ms=6)
    ax.axhline(20,c=OR,lw=1,ls=(0,(5,3))); ax.axhline(5,c=OR,lw=1,ls=(0,(1,2))); ax.text(212,21,'20 %: mark for one settlement',ha='right',va='bottom',fontsize=10,color='#A8400F'); ax.text(212,6.1,'5 %: drop mark',ha='right',va='bottom',fontsize=10,color='#A8400F')
    ax.annotate('All 1,752 buildings together',(28,30.4),(46,37.5),fontsize=11,color=BL,arrowprops=dict(arrowstyle='-',color=BL,lw=.8)); ax.annotate('One line per settlement',(23,41),(46,42.5),fontsize=11,color=GR,arrowprops=dict(arrowstyle='-',color=GR,lw=.8)); ax.annotate('Frozen setting',(100,1.4),(100,12),fontsize=10,ha='center',arrowprops=dict(arrowstyle='->',lw=.8))
    ax.set_xscale('log'); ax.set_xticks(L,[str(l) for l in L]); ax.minorticks_off(); ax.set(ylim=(-1.5,46),xlim=(18,215),xlabel='How far people may walk off a path (m, log scale)',ylabel='Out by (a) uphill but not by (c), %',title='The answer rests on walking off the path')
    f.savefig(O+'/fig3_off_path.png'); check_figure(f,O+'/fig3_off_path.png',6,8); plt.close(f)
if __name__=='__main__':
    apply_figure_style(sizes=(11,10,9)); fig_map(); fig_out(); fig_offpath()
