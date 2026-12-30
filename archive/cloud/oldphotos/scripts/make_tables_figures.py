"""Tables and figures from the result files. Run after run_all.py, shape_make.py, extras.py and extras_spring.py.
Usage: python make_tables_figures.py OUTPUT_FOLDER   (OP_CACHE = the cache folder the other scripts used)"""
import sys,os,json,numpy as np,pandas as pd,shapely,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D as D
C=os.environ.get('OP_CACHE','opcache'); OUT=sys.argv[1]; os.makedirs(OUT+'/tables',exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.titlesize':10,'axes.labelsize':10,'legend.fontsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'savefig.dpi':400,'axes.titlelocation':'left'})
F=lambda s:json.load(open(f'{C}/frozen_{s}.json')); L=lambda s,w:json.load(open(f'{C}/res_{s}_{w}.json'))
sites=['xinmo_2017','karrat_2017','villa_2017','hitardalur_2018','baige_2018','elliot_2020','sedongpu_2021','ecstall_2022','lamplugh_2022','iliamna_2023','peters_2023','dickson_2023','blatten_2025','mataian_2025','tracyarm_2025']
def why(q):
    if q is None: return 'too few image pairs or like slopes measured'
    if not np.isfinite(q['v']): return 'slope itself not trackable outside mapped ice or no steady ground near'
    if q['like_n']<30: return 'under 30 like slopes'
    return 'usable' if q['smallest_visible']<=1 else 'cannot tell: smallest visible creep above 1 m/yr'
rng=np.random.default_rng(99); like=[]; rows=[]
for s in ['langtang_2026']+sites:
    f=F(s); perm=None
    for w in (['P1','P2','P3','P4'] if s=='langtang_2026' else ['W10','P2','P1']):
        q=L(s,w); d=sorted({i['date'] for k,v in f['windows'].items() if k.startswith(w+'|') for h in v for i in h}); r=dict(site=s,window=w,failure=f['failure'],volume_million_m3=f['volume_m3']/1e6,first_image=d[0] if d else '',last_image=d[-1] if d else '',images=len(d),status=why(q))
        if q:
            r.update({k:v for k,v in q.items() if k not in('speeds','by_sensor')}); N=len(f['like']); perm=rng.permutation(N) if perm is None else perm
            like+=[(s,w,f'{s}_L{perm[i]:03d}',round(q['speeds'][1+i],3)) for i in range(N) if np.isfinite(q['speeds'][1+i])]
        rows.append(r)
pd.DataFrame(rows).round(3).to_csv(OUT+'/tables/speeds.csv',index=False); pd.DataFrame(like,columns=['site','window','anonymous_id','speed_m_yr']).sort_values(['site','window','anonymous_id']).to_csv(OUT+'/tables/like_slope_speeds.csv',index=False)
G=json.load(open(C+'/gate.json')); pd.DataFrame(G['a']).to_csv(OUT+'/tables/gate_a_known_shifts.csv',index=False); pd.DataFrame([dict(images=k,**G['b_'+k]) for k in('LC08','S2','both')]).to_csv(OUT+'/tables/gate_b_chamoli.csv',index=False)
# figure 1
f=F('langtang_2026'); poly=shapely.from_wkt(f['outline_wkt']); c=f['centroid']; h=1500; I=C+'/img/langtang_2026/'
def cut(stem):
    a=np.load(I+stem+'.npy',mmap_mode='r'); m=json.load(open(I+stem+'.json')); r=m['res']; n=int(h/r); ci=int(round((c[0]-m['x0'])/r)); ri=int(round((m['y0']-c[1])/r)); return np.asarray(a[ri-n:ri+n,ci-n:ci+n]).astype(float),[m['x0']+(ci-n)*r-c[0],m['x0']+(ci+n)*r-c[0],m['y0']-(ri+n)*r-c[1],m['y0']-(ri-n)*r-c[1]]
def st(x): lo,hi=np.percentile(x,1),np.percentile(x,99); return np.clip((x-lo)/(hi-lo),0,1)
fig,ax=plt.subplots(1,3,figsize=(7.08,2.95),layout='constrained')
for a,(t,s) in zip(ax,[('8 May 1989, Landsat 5 (30 m)',[f'LT05_19890508_{b}' for b in('B5','B4','B3')]),('11 Apr 2020, Landsat 8 (30 m)',[f'LC08_20200411_{b}' for b in('B6','B5','B4')]),('12 Mar 2026, Sentinel-2 (10 m)',['S2_20260312_nir'])]):
    z=[cut(q) for q in s]; im=np.dstack([st(q[0]) for q in z]) if len(z)==3 else st(z[0][0]); a.imshow(im,extent=z[0][1],cmap='gray',interpolation='nearest'); xy=np.array(poly.exterior.coords)-np.array(c); a.plot(xy[:,0],xy[:,1],color='#ffe100',lw=1.4); a.set(xlim=(-1470,1470),ylim=(-1470,1470),xticks=[],yticks=[]); a.set_title(t,fontsize=9)
ax[0].plot([-1350,-350],[-1330]*2,color='w',lw=3); ax[0].text(-850,-1270,'1 km',color='w',ha='center'); fig.savefig(OUT+'/fig1_langtang_then_now.png'); plt.close(fig)
B='#C2410C'
def strip(a,y,s,w,solid,seed,X):
    q=L(s,w); v=np.array(q['speeds'][1:1+len(F(s)['like'])]); v=v[np.isfinite(v)]; r=np.random.default_rng(seed); a.scatter(np.clip(v,*X),y+r.uniform(-.22,.22,len(v)),s=5,color='#B5B5B5',lw=0); a.plot([q['like_p95']]*2,[y-.34,y+.34],color='#222',lw=1.6); a.plot([max(q['lo'],X[0]),min(q['hi'],X[1])],[y,y],color=B,lw=1.6); a.scatter([q['v']],[y],s=48,marker='D',facecolor=B if solid else 'w',edgecolor=B,lw=1.4,zorder=5)
def leg(fig): fig.legend(handles=[D([],[],marker='D',color=B,label='slope that fell (line: 5–95 % range)'),D([],[],marker='D',color=B,mfc='w',label='same, but cannot tell'),D([],[],marker='o',color='#B5B5B5',ls='',ms=3,label='like slopes that stood'),D([],[],color='#222',marker='|',ls='',ms=11,label='speed 5 % of like slopes exceed')],loc='outside lower center',ncols=2)
fig,a=plt.subplots(figsize=(7.08,3.3),layout='constrained')
for i,w in enumerate(['P1','P2','P3','P4']): strip(a,3-i,'langtang_2026',w,w in('P2','P4'),i,(-3,3))
a.axvline(0,color='#999',lw=.8,ls=':'); a.set_yticks([3,2,1,0],['1988–1999','1999–2010','2010–2015','2015–Jan 2025']); a.set_xlabel('Downslope speed (m per year)'); a.set_title('Langtang never stood out from like slopes in any period'); leg(fig); fig.savefig(OUT+'/fig2_langtang_speed.png'); plt.close(fig)
names=dict(baige_2018='Baige 2018',mataian_2025="Matai'an 2025",elliot_2020='Elliot Creek 2020',villa_2017='Villa Santa Lucía 2017',ecstall_2022='Ecstall 2022',tracyarm_2025='Tracy Arm 2025',xinmo_2017='Xinmo 2017',iliamna_2023='Iliamna 2023',blatten_2025='Blatten 2025',karrat_2017='Karrat 2017',dickson_2023='Dickson Fjord 2023')
fig,(a,b)=plt.subplots(2,1,figsize=(7.08,6.6),layout='constrained',height_ratios=[11,3.6],sharex=True)
for i,s in enumerate(names): strip(a,10-i,s,'W10',s not in('karrat_2017','dickson_2023'),i,(-1.5,4))
for i,w in enumerate(['P1','P2','W10']): strip(b,2-i,'baige_2018',w,True,i+40,(-1.5,4))
a.set_yticks(range(10,-1,-1),list(names.values())); b.set_yticks([2,1,0],['1988–1995','2000–2009','2008–2018']); a.set_title('Ten years before failure: 3 of 9 usable slopes beat their like slopes'); b.set_title('Baige over three decades'); b.set_xlabel('Downslope speed (m per year)')
for q in (a,b): q.axvline(0,color='#999',lw=.8,ls=':')
leg(fig); fig.savefig(OUT+'/fig3_other_failures.png'); plt.close(fig)
