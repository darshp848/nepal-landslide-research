"""signtest, additions made after the first results (added later). Marks are not touched."""
import sys,json,pickle,glob; sys.path.insert(0,'./work/fc/pt'); import numpy as np,pandas as pd,pt_analyse as A; from pt_analyse import P,F; from scipy.stats import chi2; from scipy import ndimage as ndi
O=json.load(open(P+'sg/signtest_result.json')); q=pd.read_pickle(P+'sg/quiet.pkl'); cl=pd.read_pickle(P+'sg/clusters.pkl'); pt=pd.read_pickle(P+'sg/plants.pkl'); RS=[r for f in sorted(glob.glob(P+'sg/B*.pkl')) for r in pickle.load(open(f,'rb'))]; L8={}
# 1 the same speeds, peak position between the 0.1 cm/yr steps by a parabola
fine={}
for r in RS:
    fr=A.frame(r['frame'],r['pairs'])
    for i,x in enumerate(r['quiet']):
        for k in 'TA':
            for c in 'LS':
                m_=fr['q'+c]; w=x[k]['W'][m_]>0
                if w.sum()<30: continue
                y=(fr['E'][c]@x[k]['Z'][m_]).real; j=int(y.argmax()); d=0 if j in(0,len(y)-1) else (y[j-1]-y[j+1])/(2*(y[j-1]-2*y[j]+y[j+1])); fine[f"{r['block']}{r['L']}{i}",k,c]=(fr['V'][c][j]+d*.1)*(1 if k=='T' else -1)
cells=np.unique(q.cell); rng=np.random.default_rng(3); dr=rng.integers(0,len(cells),(2000,len(cells))); o={}
for c,nm in (('L','pairs_72_96_days'),('S','pairs_to_24_days')):
    B={};z={}
    for k in 'TA':
        d=q[q.kind==k]; v=np.array([fine.get((p,k,c),np.nan) for p in d.pair]); ix=[np.flatnonzero((d.cell.values==x)&np.isfinite(v)) for x in cells]; B[k]=np.array([np.median(v[np.concatenate([ix[j] for j in w])]) for w in dr]); z['TOWARDS' if k=='T' else 'AWAY']=[round(float(x),3) for x in (np.nanmedian(v),*np.percentile(B[k],[2.5,97.5]))]
    f=lambda a,b:[round(float(x),3) for x in (a,*np.percentile(b,[2.5,97.5]))]; z['fixed_sign_part']=f((z['TOWARDS'][0]+z['AWAY'][0])/2,(B['T']+B['A'])/2); z['downhill_part']=f((z['TOWARDS'][0]-z['AWAY'][0])/2,(B['T']-B['A'])/2); o[nm]=z
L8['finer_line_of_sight_medians']=o
# 2 mirror images: is there a stronger AWAY find near a TOWARDS find in the same look, as the pulled reference would need?
G,_=F.grid(); T=cl[(cl.way=='down')&(cl.kind=='T')].copy(); near=[]
for (b,L),g in T.groupby(['block','L']):
    R=pickle.load(open(f'{P}out/{b}.pkl','rb')); fl=np.any([R['flag']['all','down',L][m] for m in ('S1','S2')],0)&R['srch'][L]; tow=R['geo'][L]['sens']>0; l,n=A.m.clusters(fl); aw=fl&~tow; W=ndi.gaussian_filter(aw.astype('f8'),15,mode='constant'); D=ndi.distance_transform_edt(~aw) if aw.any() else np.full(fl.shape,999.); own=[i for i in range(1,n+1) if ((l==i)&tow).sum()*2>(l==i).sum()]
    assert len(own)==len(g); near+=[(ix,float(D[(l==i)&tow].min())*.105,float(W[(l==i)&tow].mean())) for ix,i in zip(g.index,own)]
N=pd.DataFrame(near,columns=['ix','km','w']).set_index('ix'); T=T.join(N); L8['mirror_check']=dict(TOWARDS_finds=len(T),nearest_AWAY_find_over_1500_m=int((T.km>1.5).sum()),over_3000_m=int((T.km>3).sum()),of_the_passing=int(T.pL.sum()),passing_over_1500_m=int((T.pL&(T.km>1.5)).sum()),passing_over_3000_m=int((T.pL&(T.km>3)).sum()),share_of_reference_weight_on_AWAY_finds=dict(median=round(float(T.w.median()),4),max=round(float(T.w.max()),4)),passing_where=T[T.pL].groupby(['block','L']).size().rename(lambda x:x).reset_index().values.tolist(),cells_all=int(T.cell.nunique()),cells_passing=int(T[T.pL].cell.nunique()),units_passing=int(T[T.pL].mainunit.nunique()))
# how big would a mirror signal be: planted AWAY-like patch covering share w of the reference moves the rest by w x its speed
A_=cl[(cl.way=='down')&(cl.kind=='A')&cl.vS.notna()]; L8['mirror_check']['median_line_of_sight_short']=dict(TOWARDS=round(float(T.los.median()),2),AWAY=round(float(A_.los.median()),2)); S_=T[T.pL]; L8['mirror_check']['smallest_line_of_sight_speed_of_passing_short_and_long']=[round(float(S_.los.min()),2),round(float((S_.vL*S_.sens.clip(lower=.3)).min()),2)]
# 3 reach of the test, and passes on either pair length
D=O['part2_3_all_ground']; dens=D['AWAY']['pass_long']/D['AWAY']['km2']; L8['ground_needed_for_HOLDS_km2']=round(3.6889/(.25*dens*D['q']['los_found_and_passes'][1])); anyA=(cl.pL|cl.pM)&(cl.way=='down')&(cl.kind=='A'); L8['route_U_passes_on_72_96_or_36_60']=dict(AWAY_passing=int(anyA.sum()),TOWARDS_uphill_passing=0,upper_without_recall=round(3.6889/D['TOWARDS']['km2']/(anyA.sum()/D['AWAY']['km2']),3))
n=len(T); L8['sign_only']=dict(TOWARDS_down=n,TOWARDS_up=0,upper_share_uphill=round(1-.025**(1/n),3),passing_down=int(T.pL.sum()),passing_upper_share_uphill=round(1-.025**(1/T.pL.sum()),3))
O['added_later']=L8; json.dump(O,open('signtest_result.json','w'),indent=1,default=float); print(json.dumps(L8,indent=1,default=float))
