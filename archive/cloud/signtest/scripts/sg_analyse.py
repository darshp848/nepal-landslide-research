"""signtest statistics. Follows signtest_rules.txt."""
import sys,glob,json,pickle; sys.path.insert(0,'./work/fc/pt'); import numpy as np,pandas as pd,pt_analyse as A; from pt_analyse import P,F; from scipy.stats import chi2
RS=[r for f in sorted(glob.glob(P+'sg/B*.pkl')) for r in pickle.load(open(f,'rb'))]; NB=2000; KM=111.32*np.cos(np.radians(28.29))*110.9/1e6; O={}
pl=pd.read_pickle(P+'pt/t_plant.pkl'); pr=pl[pl['mode']=='rev'].reset_index(drop=True); ci=lambda x:[round(float(v),4) for v in np.nanpercentile(x,[2.5,97.5])]; r4=lambda x:round(float(x),4)
def rowof(d,fr,sign=1): return dict(A.row(d['Z'],d['W'],d['n'],d['sens'],d['coh'],fr,False),h=d['h'],slope=d['slope'],hp=d['hp'],cell=d['cell'])
q=[];cl=[];pt=[];px=[]
for r in RS:
    fr=A.frame(r['frame'],r['pairs']); px.append(r['px'])
    for i,x in enumerate(r['quiet']):
        for k in 'TA': q.append(dict(kind=k,pair=f"{r['block']}{r['L']}{i}",block=r['block'],L=r['L'],close=bool((x['diff']<1).all()),y=x[k]['yx'][0],x=x[k]['yx'][1],**rowof(x[k],fr)))
    for c in r['clusters']: 
        e={k:c[k] for k in ('way','kind','total','ice_free','mainunit','area')}; e.update(block=r['block'],L=r['L'],n=c['n']); e.update(rowof(c,fr) if c['Z'] is not None else {}); cl.append(e)
    for p in r['plants']:
        e={k:p[k] for k in ('kind','site','area','v','los','found')}; e.update(L=r['L'],block=r['block'])
        if p['found']: Z,W,n,s,co=p['ph']; e.update(A.row(Z,W,n,s,co,fr,False))
        pt.append(e)
q,cl,pt,px=pd.DataFrame(q),pd.DataFrame(cl),pd.DataFrame(pt),pd.concat(px,ignore_index=True)
# ---- part 1
pp=q.pair.unique(); 
if (len(pp)>400): keep=set(np.random.default_rng(5).choice(pp,400,replace=False)); q=q[q.pair.isin(keep)].reset_index(drop=True)
for c in 'SL': q['down'+c]=q['lo'+c]>0; q['up'+c]=q['hi'+c]<0; q['los'+c]=q['v'+c]*q.sens.clip(lower=.3)*np.where(q.kind=='T',1,-1)
def part1(Q):
    o={}; cells=np.unique(Q.cell); rng=np.random.default_rng(3); dr=rng.integers(0,len(cells),(NB,len(cells)))
    for c,nm in (('L','pairs_72_96_days'),('S','pairs_to_24_days')):
        z={};B={}
        for k in 'TA':
            d=Q[(Q.kind==k)&Q['v'+c].notna()]; ix=[np.flatnonzero(d.cell.values==x) for x in cells]; M=[]
            for w in dr: i=np.concatenate([ix[j] for j in w]); M.append((d['down'+c].values[i].mean(),d['up'+c].values[i].mean(),np.median(d['v'+c].values[i]),np.median(d['los'+c].values[i])) if len(i) else (np.nan,)*4)
            M=np.array(M); B[k]=M[:,3]; z['TOWARDS' if k=='T' else 'AWAY']=dict(n=len(d),clearly_down=int(d['down'+c].sum()),clearly_up=int(d['up'+c].sum()),share_down=[r4(d['down'+c].mean()),*ci(M[:,0])],share_up=[r4(d['up'+c].mean()),*ci(M[:,1])],median_along_slope=[r4(d['v'+c].median()),*ci(M[:,2])],median_line_of_sight=[r4(d['los'+c].median()),*ci(M[:,3])])
        t,a=z['TOWARDS']['median_line_of_sight'],z['AWAY']['median_line_of_sight']; z['fixed_sign_part']=[r4((t[0]+a[0])/2),*ci((B['T']+B['A'])/2)]; z['downhill_part']=[r4((t[0]-a[0])/2),*ci((B['T']-B['A'])/2)]
        sg=lambda v:0 if v[1]<=0<=v[2] else int(np.sign(v[0])); z['mark']='ERROR' if sg(t)*sg(a)>0 else 'CREEP' if sg(t)>0 and sg(a)<0 else 'CANNOT TELL'; o[nm]=z
    o['patch_means']={('TOWARDS' if k=='T' else 'AWAY'):{c:r4(d[c].mean()) for c in ('n','h','slope','coh','sens','hp')} for k,d in Q.groupby('kind')}; o['pairs_of_patches']=int(len(Q)/2); o['by_look']=Q[Q.kind=='T'].L.value_counts().to_dict(); return o
O['part1']=part1(q); O['part1_close_partners']=part1(q[q.close].reset_index(drop=True)) if q.close.sum()>20 else None
# ---- part 2
cl['los']=cl.vS*cl.sens.clip(lower=.3); ok=(cl.n>=4)&cl.vS.notna(); V=A.verdict(cl[ok].reset_index(drop=True).assign(unit=lambda d:np.arange(len(d))),pr); cl['pairtest']='cannot tell'; cl['basis']=''; cl.loc[ok,'pairtest']=V.pairtest.values; cl.loc[ok,'basis']=V.basis.values; cl['pL']=(cl.pairtest=='passes')&(cl.basis=='72-96 days'); cl['pM']=(cl.pairtest=='passes')&(cl.basis=='36-60 days'); cl['mL']=cl.basis=='72-96 days'
f_=pt.found.values.astype(bool); pt['p']=False; g=pt[f_].copy().reset_index(drop=True); g['los_true']=g.los; g['los']=g.vS*g.sens.clip(lower=.3); g['unit']=np.arange(len(g)); vg=A.verdict(g,pr); pt.loc[f_,'p']=((vg.pairtest=='passes')&(vg.basis=='72-96 days')).values; pt['fv']=np.nan
km=px.assign(km2=px.n*KM); kl=km.groupby(['L','block','T']).km2.sum(); cnt=pt.groupby(['L','block','kind']).size(); pt['w']=[kl.get((a,b,k=='T'),0)/cnt[a,b,k] for a,b,k in zip(pt.L,pt.block,pt.kind)]
SZ=lambda a:np.digitize(a,[.17,.35,.7]); VC=lambda v:np.digitize(v,[3.5,7]); LC=lambda v:np.digitize(v,[1.5,3,6]); pt['sz']=pt.area.map({.1:0,.25:1,.5:2,1.:3})
def recall(d,w,col,cls):
    """weighted recall per size x class, with the size class alone where either kind has under 10 plants; {kind:(4,ncls)}"""
    nc=int(cls.max())+1; o={}; N={k:np.bincount((d.sz.values*nc+cls)[(d.kind==k).values],minlength=4*nc).reshape(4,nc) for k in 'TA'}
    for k in 'TA':
        m=(d.kind==k).values; W=np.bincount((d.sz.values*nc+cls)[m],w[m],4*nc).reshape(4,nc); H=np.bincount((d.sz.values*nc+cls)[m],(w*d[col].values)[m],4*nc).reshape(4,nc)
        with np.errstate(all='ignore'): o[k]=np.where(np.minimum(N['T'],N['A'])>=10,H/W,(H.sum(1)/W.sum(1))[:,None])
    return o
def qf(finds,col,mode,w):
    c=(VC if mode=='along' else LC)(finds.vS.values if mode=='along' else finds.los.values); cp=(VC(pt.v.values) if mode=='along' else LC(pt.los.values)); R_=recall(pt,w,col,cp); s=SZ(finds.area.values); c=np.minimum(c,R_['T'].shape[1]-1); t=np.nan_to_num(R_['T'][s,c]); a=np.maximum(np.nan_to_num(R_['A'][s,c]),.05); return float(np.mean(t/a))
sites=pt.site.unique(); sk={k:np.unique(pt.site[pt.kind==k]) for k in 'TA'}; si={s:i for i,s in enumerate(sites)}; sidx=pt.site.map(si).values
def analyse(ifree):
    X=km[km.ice_free] if ifree else km; D=cl[(cl.ice_free if ifree else True)&(cl.n>0)] if ifree else cl; dn=D[D.way=='down'].reset_index(drop=True); up=D[D.way=='up']; o={}; AW=dn[(dn.kind=='A')&dn.vS.notna()&(dn.vS>0)].reset_index(drop=True); AP=AW[AW.pL].reset_index(drop=True)
    for k,nm in (('T','TOWARDS'),('A','AWAY')):
        x=X[X['T']==(k=='T')]; a,u=dn[dn.kind==k],up[up.kind==k]; K=x.km2.sum(); o[nm]=dict(km2=round(float(K)),pixels_down=int(x.down.sum()),share_down=r4(x.down.sum()/x.n.sum()),pixels_up=int(x.up.sum()),share_up=r4(x.up.sum()/x.n.sum()),clusters_down=len(a),clusters_down_per_100km2=r4(len(a)/K*100),clusters_up=len(u),clusters_up_per_100km2=r4(len(u)/K*100),measured_on_long=int(a.mL.sum()),pass_long=int(a.pL.sum()),pass_36_60=int(a.pM.sum()),fails=int((a.pairtest=='fails').sum()),cannot_tell=int((a.pairtest=='cannot tell').sum()),pass_long_of_all=r4(a.pL.mean()),pass_long_of_measured=r4(a.pL.sum()/max(a.mL.sum(),1)),pass_any_of_all=r4((a.pL|a.pM).mean()),passing_pixels=int(a.n[a.pL].sum()),up_measured_on_long=int(u.mL.sum()),up_pass_long=int(u.pL.sum()),median_short=r4(a.vS.median()),median_long_measured=r4(a.vL[a.mL].median()))
    # clusters of the other kind hold some pixels of this one; passing ground counts the cluster's own-kind pixels
    w0=pt.w.values; Q0={(m,c):qf(AW if c=='found' else AP,c,m,w0) for m in ('along','los') for c in ('found','p')}
    cells=np.unique(np.r_[X.cell.unique(),dn.cell.dropna().unique()]).astype(int); ci_={c:i for i,c in enumerate(cells)}; nC=len(cells); bc=lambda d,w=None:np.bincount(d.cell.map(ci_).values.astype(int),None if w is None else w.values.astype(float),nC); dc=dn[dn.cell.notna()]
    arr={}
    for k in 'TA':
        x=X[X['T']==(k=='T')]; a=dc[dc.kind==k]; arr[k]=dict(km=bc(x,x.km2),px=bc(x,x.down),cl=bc(a),ppx=bc(a[a.pL],a.n[a.pL]),pcl=bc(a[a.pL]))
    # reweighting of AWAY ground to the TOWARDS ground's block, slope, height
    ks=['block','sl','he']; tw=X[X['T']].groupby(ks).n.sum(); aw=X[~X['T']].groupby(ks).n.sum(); wt=(tw/aw).replace(np.inf,np.nan); xa=X[~X['T']].copy(); xa['w']=[wt.get(k,0) for k in zip(xa.block,xa.sl,xa.he)]; xa['w']=xa.w.fillna(0); arr['M']=dict(km=bc(xa,xa.km2*xa.w),px=bc(xa,xa.down*xa.w)); o['matched_AWAY']=dict(share_of_TOWARDS_ground_with_partner=r4(tw[[i for i in tw.index if i in aw.index]].sum()/tw.sum()),share_down=r4((xa.down*xa.w).sum()/(xa.n*xa.w).sum()))
    rng=np.random.default_rng(3); BQ={k:[] for k in Q0}; dr=rng.integers(0,nC,(NB,nC)); cw=np.stack([np.bincount(i,minlength=nC) for i in dr])
    for _ in range(NB):
        mult=np.zeros(len(sites))
        for k in 'TA': i=rng.integers(0,len(sk[k]),len(sk[k])); np.add.at(mult,[si[s] for s in sk[k][i]],1)
        w=w0*mult[sidx]
        for key in Q0: BQ[key].append(qf(AW if key[1]=='found' else AP,key[1],key[0],w))
    BQ={k:np.array(v) for k,v in BQ.items()}; o['q']={f'{m}_{"found" if c=="found" else "found_and_passes"}':[r4(Q0[m,c]),*ci(BQ[m,c])] for m,c in Q0}
    S=lambda k,n:cw@arr[k][n]; o['route_D']={}; o['route_U']={}
    for nm,num,qk in (('all_finds_ground','px',('along','found')),('all_finds_clusters','cl',('along','found')),('passing_ground','ppx',('along','p')),('passing_clusters','pcl',('along','p'))):
        den=lambda k:arr[k][num].sum()/arr[k]['km'].sum()
        with np.errstate(all='ignore'): b=1-(S('T',num)/S('T','km'))/BQ[qk]/(S('A',num)/S('A','km'))
        raw=1-den('T')/Q0[qk]/den('A'); o['route_D'][nm]=dict(share=r4(max(raw,0)),range=[max(v,0) for v in ci(b)],before_cut=[r4(raw),*ci(b)],density_ratio_TOWARDS_to_AWAY=r4(den('T')/den('A')))
    with np.errstate(all='ignore'): b=1-(S('T','px')/S('T','km'))/BQ['along','found']/(S('M','px')/S('M','km'))
    raw=1-(arr['T']['px'].sum()/arr['T']['km'].sum())/Q0['along','found']/(arr['M']['px'].sum()/arr['M']['km'].sum()); o['route_D']['all_finds_ground_matched']=dict(share=r4(max(raw,0)),range=[max(v,0) for v in ci(b)],before_cut=[r4(raw),*ci(b)])
    for nm,cu,cd,qk in (('all_finds',o['TOWARDS']['clusters_up'],o['AWAY']['clusters_down'],('los','found')),('passing',o['TOWARDS']['up_pass_long'],o['AWAY']['pass_long'],('los','p'))):
        hi=chi2.ppf(.975,2*cu+2)/2; lo=chi2.ppf(.025,2*cu)/2 if cu else 0.; dA=cd/o['AWAY']['km2']; o['route_U'][nm]=dict(uphill_clusters=cu,exact_upper_count=r4(hi),share=r4(cu/o['TOWARDS']['km2']/Q0[qk]/dA),upper_with_q=r4(hi/o['TOWARDS']['km2']/Q0[qk]/dA),upper_with_low_q=r4(hi/o['TOWARDS']['km2']/max(ci(BQ[qk])[0],1e-6)/dA),lower=r4(lo/o['TOWARDS']['km2']/Q0[qk]/dA))
    U_,D_=o['route_U']['passing'],o['route_D']['passing_ground']; o['mark']='HOLDS' if U_['upper_with_low_q']<=.25 and D_['range'][1]<=.25 else 'DOUBTFUL' if max(U_['share'],D_['share'])>.5 else 'PARTLY'; return o
O['part2_3_all_ground']=analyse(False); O['part2_3_ice_free']=analyse(True)
R_=recall(pt,pt.w.values,'found',np.zeros(len(pt),int)); Rp=recall(pt,pt.w.values,'p',np.zeros(len(pt),int)); O['planted']=dict(plants={k:int((pt.kind==k).sum()) for k in 'TA'},sites={k:len(sk[k]) for k in 'TA'},found_by_size={k:[r4(v) for v in R_[k][:,0]] for k in 'TA'},found_and_passes_by_size={k:[r4(v) for v in Rp[k][:,0]] for k in 'TA'},found={k:r4(np.average(pt.found[pt.kind==k],weights=pt.w[pt.kind==k])) for k in 'TA'},found_and_passes={k:r4(np.average(pt.p[pt.kind==k],weights=pt.w[pt.kind==k])) for k in 'TA'},mean_view={k:r4(np.average((pt.los/pt.v)[pt.kind==k],weights=pt.w[pt.kind==k])) for k in 'TA'})
O['marks']=dict(quiet_ground=O['part1']['pairs_72_96_days']['mark'],finds=O['part2_3_all_ground']['mark'],finds_ice_free=O['part2_3_ice_free']['mark']); O['blocks']=sorted({r['block'] for r in RS})
q.to_pickle(P+'sg/quiet.pkl'); cl.to_pickle(P+'sg/clusters.pkl'); pt.to_pickle(P+'sg/plants.pkl'); json.dump(O,open(P+'sg/signtest_result.json','w'),indent=1,default=float); print(json.dumps(O,default=float))
