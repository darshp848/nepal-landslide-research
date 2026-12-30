"""Step 6: score blind, then open the key. Writes the tables and summary.json. Pass marks as given in TASK.md."""
from common import *
from score import *
import pandas as pd
from statsmodels.stats.contingency_tables import StratifiedTable
from scipy import stats
FZ=json.load(open(RES+'tables/frozen_cases.json')); S=parts('sites'); K=parts('controls'); TB=RES+'tables/'
blind={}; info={}
for id in FZ['measure']:                                  # ---- blind part: codes only
    f=WORK+f'blind/{id}.json'
    if not os.path.exists(f): continue
    R=json.load(open(f)); info[id]=R
    if not R['info']: continue
    H,nh=judge(R['rows'],'height'); D,nd=judge(R['rows'],'shift'); blind[id]=dict(H=H,nh=nh,D=D,nd=nd)
json.dump(blind,open(WORK+'blind_scores.json','w')); print('blind scores written, sha256',sha(WORK+'blind_scores.json'))
rows=[]                                                   # ---- key opened
for id,b in blind.items():
    key=json.load(open(WORK+f'blind/{id}.key.json')); R={r['code']:r for r in info[id]['rows']}; cs=K[id]['scar']['controls']
    for code,i in key.items():
        r=R[code]; h,d=r['h'],r['d']; c=K[id]['scar']['st'] if i==0 else cs[i-1]
        rows.append(dict(case=id,footprint=code,failed=int(i==0),slope=round(c['slope'],1),aspect_grid=round(c['az']),height_m=round(c['z']),relief_m=round(c['relief']),ice_share=round(c['ice'],2),match_level=0 if i==0 else c['level'],
          upper_change_m=h['up'],lower_change_m=h['low'],whole_change_m=h['all'],upper_valid=h['up_valid'],lower_valid=h['low_valid'],height_state=b['H'][code]['state'],height_score=b['H'][code]['score'],height_p=b['H'][code]['p'],
          downslope_shift_m=d.get('down'),cross_shift_m=d.get('cross'),patches=d['chips'],patches_ok=d['chips_ok'],shift_state=b['D'][code]['state'],shift_p=b['D'][code]['p']))
A=pd.DataFrame(rows); A.round(3).to_csv(TB+'scores_all_footprints.csv',index=False)
F=A[A.failed==1].set_index('case')
def ortab(X,col,yes,sub=None):
    """Mantel-Haenszel odds ratio stratified by case: failed against like slopes"""
    T=[]
    for id,g in X.groupby('case'):
        a=g[g.failed==1][col].isin(yes).sum(); n1=(g.failed==1).sum(); c=g[g.failed==0][col].isin(yes).sum(); n0=(g.failed==0).sum()
        if n1 and n0: T.append([[a,n1-a],[c,n0-c]])
    if not T: return None
    T=np.array(T,float); P=T.sum(0); r=dict(failed_yes=int(P[0,0]),failed_n=int(P[0].sum()),like_yes=int(P[1,0]),like_n=int(P[1].sum()))
    if P[0,0]==0 or P[0,1]==0:
        lo,hi=stats.beta.ppf([.025,.975],[max(P[0,0],1e-9),P[0,0]+1],[P[0,1]+1,max(P[0,1],1e-9)]); lo=0 if P[0,0]==0 else lo; o=P[1,0]/P[1,1]
        r.update(odds_ratio=0. if P[0,0]==0 else None,lo=float(lo/(1-lo)/o) if P[0,0] else 0.,hi=float(hi/(1-hi)/o) if P[0,1] else None,method='exact binomial against pooled like-slope odds'); return r
    s=StratifiedTable([t for t in T]); lo,hi=s.oddsratio_pooled_confint(); r.update(odds_ratio=float(s.oddsratio_pooled),lo=float(lo),hi=float(hi),method='Mantel-Haenszel, one stratum per case'); return r
def verdict(n,k): return 'not testable' if n<8 else 'useful sign' if k/n>=.4 else 'drop' if k/n<.2 else 'undecided'
Y=['seen and moving']; out={}
grp={'all':list(blind)}
for g in('ice or ice-and-rock','deep rock slide','smaller rock fall'): grp[g]=[i for i in blind if S[i]['group']==g]
grp['source mostly free of mapped ice (<30 %)']=[i for i in blind if S[i]['ice']<.3]
grp['same-season pairs (45 days)']=[i for i in blind if S[i]['pair']['doy']<=45]
grp['good-quality pairs']=[i for i in blind if S[i]['pair']['quality']=='good']
grp['published source outline']=[i for i in blind if S[i]['outline']=='source']
grp['last strip within 2 years of failure']=[i for i in blind if S[i]['pair']['gap']<=730]
for which,st,n,mn in(('height','height_state','nh',MIN_LIKE),('shift','shift_state','nd',MIN_LIKE_SHIFT)):
    out[which]={}
    for g,ids in grp.items():
        X=A[A.case.isin(ids)]; f=X[X.failed==1]; l=X[X.failed==0]
        us=[i for i in ids if F.loc[i,st]!='not measurable' and blind[i][n]-1>=mn]
        U=X[X.case.isin(us)&(X[st]!='not measurable')]; k=int((F.loc[us,st]=='seen and moving').sum()) if us else 0
        ci=stats.binomtest(k,len(us)).proportion_ci() if us else None
        out[which][g]=dict(cases=len(ids),usable=len(us),moving=k,share=k/len(us) if us else None,share_ci=[ci.low,ci.high] if us else None,p_vs_5pct=stats.binomtest(k,len(us),.05,alternative='greater').pvalue if us else None,verdict=verdict(len(us),k),
          failed_states=f[st].value_counts().to_dict(),like_states=l[st].value_counts().to_dict(),odds_ratio=ortab(U,st,Y),not_measurable=ortab(X,st,['not measurable']))
# either sign, uphill false hits, single-part checks
u=[i for i in blind if F.loc[i,'height_state']!='not measurable' and blind[i]['nh']-1>=MIN_LIKE]
out['uphill']={}
for lab,X in(('failed',A[(A.failed==1)]),('like',A[A.failed==0])):
    X=X[X.shift_state!='not measurable']; n=0; m=0
    for id,g in X.groupby('case'):
        ref=A[(A.case==id)&(A.shift_state=='seen and moving')].downslope_shift_m
        if len(ref)==0: continue
        thr=ref.min(); n+=len(g); m+=int((g.downslope_shift_m<=-thr).sum())
    out['uphill'][lab]=dict(uphill_as_strong_as_a_hit=m,n=n)
pl=dict(height5=[0,0,0],shift3=[0,0,0]); per={}
for id,R in info.items():
    if not R['info']: continue
    by={r['code']:r for r in R['rows']}; key=json.load(open(WORK+f'blind/{id}.key.json')); like=[c for c in by if key[c]!=0]
    for kk,L in R['planted'].items():
        w='height' if kk[0]=='h' else 'shift'; f='h' if w=='height' else 'd'; a=[0,0,0]
        for c,q in zip(R['pick'],L):
            if not by[c][f]['ok'] or not q[f]['ok']: a[2]+=1; continue
            J,n=judge([dict(code=x,h=(q if x==c else by[x])['h'],d=(q if x==c else by[x])['d']) for x in like],w); a[1]+=1; a[0]+=J[c]['state']=='seen and moving'
        per.setdefault(id,{})[kk]=a; pl[kk]=[x+y for x,y in zip(pl[kk],a)]
out['planted_in_case_pairs']={k:dict(recovered=v[0],tested=v[1],not_measurable=v[2]) for k,v in pl.items()}
L=[]
for id,d in S.items():
    if d['role']!='case': continue
    p=d.get('pair') or {}; r=F.loc[id].to_dict() if id in F.index else {}; b=blind.get(id); q=info.get(id,{})
    st=d['status'] if d['status']!='ok' else FZ['not_measured'].get(id) or ('alignment failed' if not b else 'fewer than 50 like slopes seen' if b['nh']-1<MIN_LIKE else 'measured')
    L.append(dict(case=id,name=d.get('note','')[:40],inventory=d.get('inventory'),failed_on_or_after=d.get('absent'),seen_failed=d.get('present'),group=d.get('group'),published_type=d.get('ptype'),outline=d.get('outline'),lon=d.get('lon'),lat=d.get('lat'),area_m2=d.get('area_m2'),length_m=d.get('length_m'),slope=d.get('slope'),height_m=d.get('z'),ice_share=d.get('ice'),status=st,
      strip1=p.get('t1'),strip2=p.get('t2'),years_between=round(p['dt']/365.25,2) if p else None,years_before_failure=round(p['gap']/365.25,2) if p else None,season_gap_days=p.get('doy'),pair_quality=p.get('quality'),id1=p.get('id1'),id2=p.get('id2'),aligned_on=(q.get('info') or {}).get('stable_kind'),stable_spread_m=(q.get('info') or {}).get('nmad_after'),
      like_slopes=len(K[id]['scar']['controls']) if id in K else None,like_seen_height=b['nh']-(r.get('height_state')!='not measurable') if b else None,like_seen_shift=b['nd']-(r.get('shift_state')!='not measurable') if b else None,
      **{k:r.get(k) for k in('upper_change_m','lower_change_m','whole_change_m','height_state','height_p','downslope_shift_m','shift_state','shift_p')},planted_5m_recovered='/'.join(map(str,per[id]['height5'][:2])) if id in per and 'height5' in per[id] else None,planted_3m_shift_recovered='/'.join(map(str,per[id]['shift3'][:2])) if id in per and 'shift3' in per[id] else None))
L=pd.DataFrame(L).round(3); L.to_csv(TB+'cases.csv',index=False); out['case_status']=L.status.value_counts().to_dict(); out['candidates']=len(L)
json.dump(out,open(TB+'summary.json','w'),indent=1); print(json.dumps(out,indent=1))
