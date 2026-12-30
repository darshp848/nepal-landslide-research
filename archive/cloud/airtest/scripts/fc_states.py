"""fillcat: from block results to one state per unit, the repeat test, speeds and their change. usage: fc_states.py
Prints counts only; never prints anything about the five units of the slope that failed (fc_last.py does that, last)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,pickle,glob,numpy as np,pandas as pd; import fc_core as F; from fc_core import m
from scipy import ndimage as ndi
P=F.P; KNN=40; MINPX=4; rng=np.random.default_rng(7)
def load():
    B={}
    for b in F.BLOCKS:
        f=f'{P}{F.TAG}out/{b[0]}.pkl'
        if os.path.exists(f): B[b[0]]=pickle.load(open(f,'rb'))
    return B
def cat():
    U=pd.read_csv('./work/packet/units.csv',low_memory=False); G,ids=F.grid(); assert (U.unit_id.values==ids).all(); return U,G
def mosaic(B):
    """Full-window maps: per track, searched ground, view, coherence, flags."""
    Z=lambda t='?':np.zeros((F.HH,F.WW),t); M={}
    for t in F.TRACKS: M[t]=dict(sr=Z(),cov=Z(),has=Z(),vis=Z(),sens=Z('f4'),coh=Z('f4'),sg=Z('f4'),piece=np.full((F.HH,F.WW),'',dtype='<U14')); M[t].update({(r,s,me):Z() for r in F.RUNS for s in('down','up') for me in('S1','S2','F')})
    com=dict(ice=Z(),gentle=Z(),block=np.full((F.HH,F.WW),'',dtype='<U3'))
    for bn,o in B.items():
        b=o['block']; y0,y1,x0,x1=o['ext']; i=(slice(b[1]-y0,b[2]-y0),slice(b[3]-x0,b[4]-x0)); g=(slice(b[1],b[2]),slice(b[3],b[4])); com['block'][g]=bn
        for L,q in o['info'].items():
            t=q['track']; e=o['geo'][L]; k=e['cov'][i]; D=M[t]
            for n,a in (('sr',o['srch'][L]),('cov',e['cov']),('has',e['has']),('vis',e['vis']&e['cov'])): D[n][g]|=a[i]&k
            for n in ('sens','coh','sg'): D[n][g]=np.where(k,e[n][i],D[n][g])
            D['piece'][g]=np.where(k,bn+'|'+L,D['piece'][g]); com['ice'][g]|=e['ice'][i]&k; com['gentle'][g]|=(e['slope'][i]<10)&k
            for r in F.RUNS:
                for s in ('down','up'):
                    for me in ('S1','S2','F'): D[r,s,me][g]|=o['flag'][r,s,L][me][i]
    return M,com
def main():
    B=load(); U,G=cat(); nU=len(U); M,com=mosaic(B); g=G.ravel(); W=F.wc(); cnt=lambda a: np.bincount(g,np.asarray(a,'f8').ravel(),nU+1)[1:]; npx0=cnt(np.ones(G.shape)); npx=np.maximum(npx0,1); done=(cnt(com['block']!='')>=.5*npx)&(npx0>0); pxkm=111.32*np.cos(np.radians(28.29))*110.9/1e6
    bl=np.array(sorted(B)); bc=np.stack([cnt(com['block']==b) for b in bl]); ublock=bl[bc.argmax(0)]
    TB=pd.DataFrame([dict(o['tab'][r]) for o in B.values() for r in F.RUNS]); trust={r:{x.block:x.flagged_share<=F.TRUST for x in TB[TB.run==r].itertuples()} for r in F.RUNS}; tr={r:np.array([trust[r][b] for b in ublock]) for r in F.RUNS}
    # smallest speed found, per unit and look
    PLT={}
    for bn,o in B.items():
        d=pd.DataFrame(o['plants'],columns=['L','site','A','v','area','meas','sens','coh','all','p1','p2','y','x']); d['bl']=bn; PLT[bn]=d
    PL=pd.concat(PLT.values(),ignore_index=True); PL.to_csv(P+F.TAG+'res/planted_rows.csv',index=False)
    wide={}
    for (bn,L,A),d in PL.groupby(['bl','L','A']):
        s=d.groupby('site').agg(meas=('meas','first'),sens=('sens','first'),coh=('coh','first')); q={r:d.pivot(index='site',columns='v',values=r)[list(F.RATES)].astype(float).values for r in F.RUNS}; k=(s.meas>=.5).values; wide[bn+'|'+L,A]=(s[['sens','coh']].values[k],{r:a[k] for r,a in q.items()})
    look={}
    for t,D in M.items():
        n=cnt(D['sr']); se=cnt(D['sr']*abs(D['sens']))/np.maximum(n,1); co=cnt(D['sr']*D['coh'])/np.maximum(n,1); sg=cnt(D['sr']*D['sg'])/np.maximum(n,1); pc=np.full(nU,'',dtype='<U14'); i=np.flatnonzero(D['sr'].ravel()&(g>0)); q=pd.Series(D['piece'].ravel()[i]).groupby(g[i]-1).agg(lambda a:a.value_counts().index[0]); pc[q.index]=q.values
        X={r:np.full(nU,np.nan) for r in F.RUNS}; UP={r:np.full(nU,np.nan) for r in F.RUNS}; ks=np.full(nU,0)
        for j in np.flatnonzero((n>=.5*npx)&(n>0)):
            a=n[j]*pxkm; A=1. if a>=1 else .5 if a>=.5 else .1 if a>=.08 else None
            if A is None or (pc[j],A) not in wide: continue
            Q,H=wide[pc[j],A]
            if len(Q)<20: continue
            sd=Q.std(0)+1e-6; nn=np.argsort((((Q-[se[j],co[j]])/sd)**2).sum(1))[:KNN]; ks[j]=len(nn)
            for r in F.RUNS:
                p=H[r][nn].mean(0)>=F.NEEDX
                if p.any(): k=int(p.argmax()); X[r][j]=F.RATES[k]; e=k
                else: continue
                while e+1<len(p) and p[e+1]: e+=1
                UP[r][j]=F.RATES[e]
        look[t]=dict(n=n,sens=se,coh=co,sg=sg,piece=pc,X=X,UP=UP)
    # flags per unit
    T=list(F.TRACKS); fl={}
    for r in F.RUNS:
        for s in ('down','up'):
            for t in T:
                D=M[t]; a={me:D[r,s,me] for me in ('S1','S2','F')}; z=np.any(list(a.values()),0); c=cnt(z); f=c>=MINPX
                l,n=ndi.label(z,np.ones((3,3))); i=np.flatnonzero(l.ravel()&1 | (l.ravel()>0));
                if len(i):          # clusters none of whose units has 4 px: the unit holding most of the cluster gets it
                    q=pd.DataFrame(dict(l=l.ravel()[i],u=g[i])); q=q[q.u>0]; h=q.groupby(['l','u']).size().reset_index(name='k'); tot=q.groupby('l').size(); top=h.sort_values('k').groupby('l').tail(1); top=top[(top.k<MINPX)&(top.l.map(tot)>=MINPX)]; f[top.u.values-1]=True
                fl[r,s,t]=f; fl[r,s,t,'slow']=cnt(a['S1']|a['S2'])>=1; fl[r,s,t,'S1']=cnt(a['S1'])>=1; fl[r,s,t,'S2']=cnt(a['S2'])>=1; fl[r,s,t,'fast']=cnt(a['F'])>=1; fl[r,s,t,'px']=c
    anyf={(r,s):np.any([fl[r,s,t] for t in T],0) for r in F.RUNS for s in ('down','up')}
    Xm={r:np.stack([look[t]['X'][r] for t in T]) for r in F.RUNS}; XB={}; XU={}; XL={}
    for r in F.RUNS:
        q=np.where(np.isnan(Xm[r]),1e9,Xm[r]); k=q.argmin(0); XB[r]=np.where(q.min(0)<1e8,q.min(0),np.nan); XU[r]=np.stack([look[t]['UP'][r] for t in T])[k,np.arange(nU)]; XL[r]=np.where(np.isnan(XB[r]),'',np.array(T)[k])
    # ground
    ice=cnt((W['ice']+W['water'])>.3)/npx; wice=cnt(W['ice'])/npx; gl=cnt(W['glac2010'])/npx; rg=cnt(W['rockgl']>=.3)/npx; veg=cnt(W['tree']+W['shrub']+W['grass']+W['crop'])/npx
    icefree=(gl<.1)&(wice<.1)
    anyvis=np.any([M[t]['vis'] for t in T],0); anycov=np.any([M[t]['cov'] for t in T],0); anyhas=np.any([M[t]['has']&M[t]['vis'] for t in T],0); bestn=np.max([look[t]['n'] for t in T],0)/npx
    s_ice=cnt(com['ice'])/npx; s_geo=cnt(~com['ice']&~anyvis)/npx; s_few=cnt(~com['ice']&anyvis&~anyhas)/npx; s_gen=cnt(~com['ice']&anyvis&anyhas&com['gentle'])/npx; cb=np.max([look[t]['coh']*(look[t]['n']>0) for t in T],0)
    state=[];reason=[]
    for j in range(nU):
        if not done[j]: state.append('not yet examined'); reason.append('block not finished' if npx0[j]>0 else 'no cell in the 0.001 degree unit grid'); continue
        if anyf['all','down'][j]:
            if tr['all'][j]: state.append('moving'); reason.append('flagged above the block threshold');
            else: state.append('searched, not measurable'); reason.append('flagged, but block not trustworthy (over 5 % of searched ground flagged)')
            continue
        if not np.isnan(XB['all'][j]): state.append('no motion above X'); reason.append(f'planted motion of {XB["all"][j]:.0f} cm/yr found in at least 80 % of tests like this unit'); continue
        if bestn[j]<.5:
            w=dict(ice=s_ice[j],geo=s_geo[j],few=s_few[j],gen=s_gen[j]); k=max(w,key=w.get)
            if k=='geo': state.append('not observable'); reason.append('shadow, layover or motion across the line of sight in every look')
            elif max(w.values())<.2: state.append('searched, not measurable'); reason.append('split between looks: no single look measures half of it')
            else: state.append('searched, not measurable'); reason.append(dict(ice='ice or snow',few='too few usable pairs',gen='ground under 10 degrees')[k])
        elif bestn[j]*npx[j]*pxkm<.08: state.append('searched, not measurable'); reason.append('measurable part under 0.08 km2')
        elif veg[j]>=.3 and cb[j]<.35: state.append('searched, not measurable'); reason.append('plants (low coherence)')
        else: state.append('searched, not measurable'); reason.append('too noisy: even planted 50 cm/yr not found in 80 % of tests')
    state=np.array(state); reason=np.array(reason); uns=U.status_reason.str.startswith('visible, no motion search').values
    # speeds from one summed phase per pair and unit (flagged footprint; whole unit for controls)
    V=np.arange(-96,96.01,.5); ph={}
    for bn,o in B.items():
        for (L,n),d in ((k,v) for k,v in o['phas'].items() if len(k)==2 and k[1] in('unit','flag','up')):
            pr,pe=o['phas'][L,'pairs']
            for c,u in enumerate(d['units']):
                k=(int(u)-1,o['info'][L]['frame'],n); a=dict(Z=d['Z'][:,c].astype('c16'),W=d['W'][:,c].astype('f8'),n=int(d['n'][c]),s=float(d['sens'][c]),sg=float(d['sg'][c]),track=o['info'][L]['track'],pairs=pr,per=np.array(pe))
                if k in ph: b=ph[k]; t=b['n']+a['n']; b.update(Z=b['Z']+a['Z'],W=b['W']+a['W'],s=(b['s']*b['n']+a['s']*a['n'])/t,sg=b['sg']+a['sg'],n=t)
                else: ph[k]=a
    cs={}
    def rate(a,nb=100):
        """Downslope speed (cm/yr) in both periods and all years: peak of the summed phasor over trial speeds; spread from resampling dates."""
        f=id(a['pairs']);
        if f not in cs:
            t1=np.array([m.yr(p[:8]) for p in a['pairs']]); t2=np.array([m.yr(p[9:]) for p in a['pairs']]); ep=sorted({e for p in a['pairs'] for e in p.split('_')}); ie={e:i for i,e in enumerate(ep)}; I=np.array([[ie[p[:8]],ie[p[9:]]] for p in a['pairs']]); r=np.random.default_rng(1); Mb=[np.ones(len(I))]
            for _ in range(nb): q=np.bincount(r.integers(0,len(ep),len(ep)),minlength=len(ep)); Mb.append(q[I[:,0]]*q[I[:,1]])
            cs[f]=(np.exp(-1j*np.outer(V,t2-t1)).astype('c8'),np.stack(Mb))
        E,Mb=cs[f]; o={}
        for r,q in (('all',np.ones(len(a['per']),bool)),('p1',a['per']==1),('p2',a['per']==2)):
            if (a['W'][q]>0).sum()<30: o[r]=(np.nan,np.nan,np.nan); continue
            c=(E[:,q]@((Mb[:,q]*a['Z'][q]).T.astype('c8'))).real; v=V[c.argmax(0)]/m.K4/max(a['s'],.3); med=np.median(v[1:]); o[r]=(float(v[0]),float(1.4826*np.median(abs(v[1:]-med))),float(c[:,0].max()/a['W'][q].sum()))
        return o
    fb=pd.DataFrame(index=range(nU)); SP={}; CT=[]
    for (u,f,n),a in ph.items():
        if n=='flag' and a['n']>=MINPX: SP[u,a['track'],f]=(rate(a),a['n'],a['s'],a['sg'])
    ctl=[k for k in ph if k[2]=='unit' and ph[k]['n']>=8 and not any(anyf[r,s][k[0]] for r in F.RUNS for s in('down','up')) and icefree[k[0]]]; ctl=[ctl[i] for i in rng.permutation(len(ctl))[:4000]]
    for k in ctl: q=rate(ph[k],nb=100); CT.append(dict(unit=k[0],track=ph[k]['track'],frame=k[1],n=ph[k]['n'],s=ph[k]['s'],**{f'{x}_{r}':q[r][i] for r in F.RUNS for i,x in enumerate(('v','e','q'))}))
    CT=pd.DataFrame(CT); rsd=lambda a: 1.4826*np.nanmedian(abs(a-np.nanmedian(a))) if np.isfinite(a).sum()>20 else np.nan
    extra={}
    for t,d in CT.groupby('track'):
        for c0,c1 in ((8,20),(20,1e9)):
            q=d[(d.n>=c0)&(d.n<c1)]; e={}
            for r in F.RUNS: e[r]=np.sqrt(max(rsd(q[f'v_{r}'].values)**2-np.nanmedian(q[f'e_{r}'])**2,0)) if len(q)>20 else np.nan
            dv=(q.v_p2-q.v_p1).values; e['d']=np.sqrt(max(rsd(dv)**2-np.nanmedian(q.e_p1**2+q.e_p2**2),0)) if len(q)>20 else np.nan; extra[t,c0]=e
    pickle.dump(dict(extra=extra,CT=CT),open(P+F.TAG+'res/controls.pkl','wb')); ex=lambda t,n: extra.get((t,8 if n<20 else 20),dict(all=np.nan,p1=np.nan,p2=np.nan,d=np.nan))
    best={}
    for (u,t,f),(q,n,s,sg) in SP.items():
        if u not in best or n*s>best[u][2]*best[u][3]: best[u]=(t,q,n,s,sg)
    # table
    R=pd.DataFrame(dict(unit_id=U.unit_id,lon=U.lon,lat=U.lat,area_km2=U.area_km2,people_within_10km_downstream=U.people_within_10km_downstream,old_state=U.status,old_was_unsearched=uns,search_state=state,X_cm_per_yr=np.where(state=='no motion above X',XB['all'],np.nan),X_tested_up_to_cm_per_yr=np.where(state=='no motion above X',XU['all'],np.nan),X_look=np.where(state=='no motion above X',XL['all'],''),reason=reason,block=ublock,block_trustworthy=tr['all']))
    old=U.status.replace(dict(no_motion_above_limit='no motion above X',not_observable='not observable',moving='moving')).values.astype(object); old[(U.status=='not_yet_examined').values&~uns]='searched, not measurable'
    R['new_state']=np.where(uns,state,old); R['new_state_source']=np.where(uns,'this search','earlier catalogue, unchanged')
    for r in F.RUNS: R[f'flagged_{r}']=anyf[r,'down']; R[f'reversed_{r}']=anyf[r,'up']; R[f'X_{r}']=XB[r]
    R['looks_measuring']=[';'.join(t for t in T if look[t]['n'][j]>=.5*npx[j]) for j in range(nU)]; R['looks_flagging']=[';'.join(t for t in T if fl['all','down',t][j]) for j in range(nU)]
    R['method']=[';'.join(x for x,k in (('smoothed stack','S1'),('phase-rate search','S2'),('fast detector','fast')) if any(fl['all','down',t][j] and fl['all','down',t,k][j] for t in T)) for j in range(nU)]
    for n,i in (('speed_look',0),): R[n]=[best[j][0] if j in best else '' for j in range(nU)]
    for r in F.RUNS: R[f'speed_{r}_cm_per_yr']=[best[j][1][r][0] if j in best else np.nan for j in range(nU)]; R[f'speed_{r}_sigma']=[float(np.hypot(best[j][1][r][1],ex(best[j][0],best[j][2])[r])) if j in best else np.nan for j in range(nU)]
    R['speed_change_sigma']=[float(np.sqrt(best[j][1]['p1'][1]**2+best[j][1]['p2'][1]**2+ex(best[j][0],best[j][2])['d']**2)) if j in best else np.nan for j in range(nU)]
    R['line_of_sight']=[('towards' if best[j][4]>0 else 'away from')+' the satellite' if j in best else '' for j in range(nU)]
    # ground under the flagged pixels
    fpx=np.any([M[t]['all','down',me] for t in T for me in ('S1','S2','F')],0); nf=np.maximum(cnt(fpx),1); fg=cnt(fpx*W['glac2010'])/nf; fr=cnt(fpx*(W['rockgl']>=.3))/nf; import cv2; near=cv2.dilate(((W['ice']>.3)).astype('u1'),np.ones((3,3)))>0; fi=cnt(fpx*near)/nf; fw=cnt(fpx*W['ice'])/nf
    gr=np.where((fg>=.5)&(fw+fi*.5>=.5),'glacier or ice',np.where((fg>=.5)|(fr>=.3),'debris on ice or rock glacier',np.where((fg<.1)&(fi<.1)&(fr<.1)&(wice<.1),'rock or soil slope','cannot tell'))); R['ground']=np.where(state=='moving',gr,''); R['glacier_share_2010']=gl.round(3); R['ice_share_2021']=wice.round(3); R['rock_glacier_share']=rg.round(3); R['ice_free']=icefree
    R['slope_deg']=U.slope_mean_deg; R['aspect_deg']=U.aspect_deg; R['elev_m']=U.elev_mean_m
    vis=np.max([look[t]['sens']*(look[t]['n']>=.5*npx) for t in T],0); R['best_view']=vis; R['coherence']=np.max([look[t]['coh']*(look[t]['n']>=.5*npx) for t in T],0); R['measured_km2']=bestn*npx*pxkm
    for t in T:
        R[f'n_{t}']=look[t]['n']; R[f'X1_{t}']=look[t]['X']['p1']; R[f'X2_{t}']=look[t]['X']['p2']; R[f'XA_{t}']=look[t]['X']['all']; R[f'sg_{t}']=look[t]['sg']
        for r in F.RUNS: R[f'f_{r}_{t}']=fl[r,'down',t]; R[f'u_{r}_{t}']=fl[r,'up',t]
    # whole-unit speed in every look (for asc/desc agreement)
    for (u,f,n),a in ph.items():
        if n=='unit' and anyf['all','down'][u] and a['n']>=MINPX: q=rate(a,nb=20); R.loc[u,f"vu_{a['track']}"]=q['all'][0]
    R.to_pickle(P+F.TAG+'res/units_full.pkl'); TB.to_pickle(P+F.TAG+'res/blocks.pkl'); np.savez_compressed(P+F.TAG+'res/maps.npz',fpx=fpx,block=com['block'],ice=com['ice'],**{f'sr_{t}':M[t]['sr'] for t in T},**{f'down_{r}_{t}':np.any([M[t][r,'down',me] for me in('S1','S2','F')],0) for t in T for r in F.RUNS},**{f'up_{r}_{t}':np.any([M[t][r,'up',me] for me in('S1','S2','F')],0) for t in T for r in F.RUNS},**{f'sg_{t}':M[t]['sg'] for t in T})
    summary(R)
# ---------- the tests ----------
def wil(k,n):
    if n==0: return (np.nan,np.nan)
    z=1.96;p=k/n;c=(p+z*z/2/n)/(1+z*z/n);h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return round(c-h,3),round(c+h,3)
def repeat(R,trusted=True,sgn='flagged',extra=None):
    """Ice-free units flagged up to 2019 and measurable in both periods: share flagged again from 2020, against 5 matched unflagged units each (same block; slope, height, facing, view, coherence, measured area)."""
    B=pd.read_pickle(P+F.TAG+'res/blocks.pkl'); ok={r:dict(zip(B[B.run==r].block,B[B.run==r].flagged_share<=F.TRUST)) for r in F.RUNS}; k=R.ice_free&R.X_p1.notna()&R.X_p2.notna()
    if trusted: k&=R.block.map(ok['p1']).fillna(False)&R.block.map(ok['p2']).fillna(False)
    if extra is not None: k&=extra
    D=R[k]; c=np.column_stack([D.slope_deg/8,D.elev_m/500,np.cos(np.radians(D.aspect_deg))/.5,np.sin(np.radians(D.aspect_deg))/.5,D.best_view/.15,D.coherence/.08,np.log(np.maximum(D.measured_km2,.01))/.5]); a=D[f'{sgn}_p1'].values; b=D[f'{sgn}_p2'].values; q=np.flatnonzero(a); n0=np.flatnonzero(~a&~D[f'flagged_p1'].values); C=[]
    for i in q:
        j=n0[D.block.values[n0]==D.block.values[i]]
        if len(j)<5: j=n0
        if len(j)<5: C.append(np.full(5,np.nan)); continue
        C.append(b[j[np.argsort(((c[j]-c[i])**2).sum(1))[:5]]].astype(float))
    C=np.array(C) if len(C) else np.zeros((0,5)); s=b[q].mean() if len(q) else np.nan; mt=np.nanmean(C) if len(q) else np.nan
    cell=(np.floor(D.lon.values[q]/.1)*1000+np.floor(D.lat.values[q]/.1)).astype(int) if len(q) else np.array([]); bs=[]; uc=np.unique(cell); r=np.random.default_rng(3)
    for _ in range(2000 if len(uc)>1 else 0):
        i=np.concatenate([np.flatnonzero(cell==x) for x in r.choice(uc,len(uc))]); bs.append((b[q][i].mean(),np.nanmean(C[i])))
    bs=np.array(bs) if bs else np.full((1,2),np.nan); ci=lambda v:[round(float(x),3) for x in np.nanpercentile(v,[2.5,97.5])]
    with np.errstate(all='ignore'): ratio=s/mt if mt else np.inf
    return dict(measurable_both=int(len(D)),flagged_first=int(len(q)),flagged_again=int(b[q].sum()) if len(q) else 0,share=None if np.isnan(s) else round(float(s),3),share_ci=ci(bs[:,0]),matched_share=None if np.isnan(mt) else round(float(mt),4),matched_ci=ci(bs[:,1]),ratio=None if np.isnan(ratio) else round(float(ratio),1),share_all_unflagged=round(float(b[n0].mean()),4) if len(n0) else None)
def change(R,mask):
    D=R[mask&R.speed_p1_cm_per_yr.notna()&R.speed_p2_cm_per_yr.notna()&R.speed_change_sigma.notna()]; z=(D.speed_p2_cm_per_yr-D.speed_p1_cm_per_yr)/D.speed_change_sigma; C=pickle.load(open(P+F.TAG+'res/controls.pkl','rb')); c=C['CT']; e=C['extra']; s=np.sqrt(c.e_p1**2+c.e_p2**2+np.array([e.get((t,8 if n<20 else 20),{}).get('d',np.nan)**2 for t,n in zip(c.track,c.n)])); zc=((c.v_p2-c.v_p1)/s).dropna()
    return dict(units=len(D),faster=int((z>2).sum()),slower=int((z<-2).sum()),luck_each_way_normal=round(len(D)*.0228,1),luck_faster_controls=round(len(D)*float((zc>2).mean()),1),luck_slower_controls=round(len(D)*float((zc<-2).mean()),1),n_controls=len(zc)),D.assign(z=z)
def agree(R,sgnpat='f_all_'):
    """Units measured (X exists) both by an ascending and a descending look: flagged by both, one, none; and the count expected if the two were independent."""
    A=['085A','012A'];Dn=['019D','121D']; mA=R[[f'XA_{t}' for t in A]].notna().any(axis=1); mD=R[[f'XA_{t}' for t in Dn]].notna().any(axis=1); q=R[mA&mD&R.block_trustworthy]; a=q[[sgnpat+t for t in A]].any(axis=1); d=q[[sgnpat+t for t in Dn]].any(axis=1); n=len(q)
    return dict(units=n,asc=int(a.sum()),desc=int(d.sum()),both=int((a&d).sum()),both_by_chance=round(float(a.sum()*d.sum()/max(n,1)),2),either=int((a|d).sum()))
def summary(R):
    B=pd.read_pickle(P+F.TAG+'res/blocks.pkl'); u=R[R.old_was_unsearched]; A=u.area_km2.sum(); O={}
    O['blocks']=B[['block','run','searched_km2','reversed_per100','down_per100','flagged_share','reversed_share','flagged_share_fast']].round(4).to_dict('records'); O['states_units']=u.new_state.value_counts().to_dict(); O['states_ground']={k:round(float(v),4) for k,v in (u.groupby('new_state').area_km2.sum()/A).items()}; O['reasons_ground']={k:round(float(v),4) for k,v in (u.groupby([u.new_state,u.reason.str.replace(r'\d+ cm/yr','X',regex=True)]).area_km2.sum()/A).rename(lambda x:x).items()} if False else {f'{a}: {b}':round(float(v),4) for (a,b),v in (u.groupby(['new_state',u.reason.str.replace(r'motion of \d+ cm/yr','motion',regex=True)]).area_km2.sum()/A).items()}
    O['X_ground']={str(k):round(float(v),4) for k,v in (u[u.new_state=='no motion above X'].groupby('X_cm_per_yr').area_km2.sum()/A).items()}
    t=(u.new_state=='moving')|((u.new_state=='no motion above X')&(u.X_cm_per_yr<=10)); O['tested_answer_ground']=round(float(u[t].area_km2.sum()/A),4); O['tested_answer_ground_trusted_blocks_only']=round(float(u[t&u.block_trustworthy].area_km2.sum()/A),4); p=u.people_within_10km_downstream=='yes'; O['tested_answer_ground_above_people']=round(float(u[t&p].area_km2.sum()/u[p].area_km2.sum()),4)
    O['moving_ground']=u[u.new_state=='moving'].ground.value_counts().to_dict(); O['repeat_main']=repeat(R); O['repeat_all_blocks']=repeat(R,False); O['repeat_reversed']=repeat(R,True,'reversed'); O['repeat_reversed_all_blocks']=repeat(R,False,'reversed'); O['repeat_unsearched_only']=repeat(R,extra=R.old_was_unsearched)
    rep=R.ice_free&R.flagged_p1&R.flagged_p2; tb=R.block_trustworthy; O['change_trusted']=change(R,rep&tb)[0]; O['change_all_blocks']=change(R,rep)[0]; O['agree']=agree(R); O['agree_reversed']=agree(R,'u_all_')
    json.dump(O,open(P+F.TAG+'res/summary.json','w'),indent=1,default=str); return O
if __name__=='__main__': os.makedirs(P+F.TAG+'res',exist_ok=True); main()
