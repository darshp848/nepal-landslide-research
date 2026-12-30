"""Scores and tables of oldphotos2, by the rules in protocol2.txt. Written and hashed before any new speed was seen.
usage: scores2.py OUT_FOLDER   (OP_ROOT, OP_PACKET as for pool.py; FIRST = first_run folder)"""
import sys,os,json,numpy as np,pandas as pd
from scipy.stats import beta,binom
from scipy.optimize import brentq,minimize_scalar
R=os.environ['OP_ROOT']; OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); FIRST=os.environ.get('FIRST','./work/pkt/first_run'); ALL=json.load(open(os.environ['OP_PACKET']+'/cases_all.json')); NEW={k:c for k,c in ALL.items() if not c['excluded']}; ORDER=open(R+'/order.txt').read().split()
def cp(k,n): return (0. if k==0 else beta.ppf(.025,k,n-k+1),1. if k==n else beta.ppf(.975,k+1,n-k)) if n else (np.nan,np.nan)
def why(q):   # the first run's test for a usable failure
    if q is None: return 'too few image pairs or like slopes measured'
    if not np.isfinite(q['v']): return 'slope itself not trackable or no steady ground near'
    if q['like_n']<30: return 'under 30 like slopes'
    return 'usable' if q['smallest_visible']<=1 else 'cannot tell: smallest visible creep above 1 m/yr'
def oddsratio(S):   # S: list of (case exposed 0/1, like slopes exposed, like slopes measured)
    S=np.array(S,float); e=S[:,0]; T=S[:,1]+e; U=S[:,2]+1-T; l=lambda b:-(e*b-np.log(np.exp(b)*T+U)).sum()
    if e.sum()==0: b=-np.inf; m=l(-30)
    else: b=minimize_scalar(l,bounds=(-10,12),method='bounded').x; m=l(b)
    f=lambda x:2*(l(x)-m)-3.841; lo=0. if e.sum()==0 else np.exp(brentq(f,-25,b)); hi=np.exp(brentq(f,max(b,-20),25)) if e.sum()<len(e) else np.inf
    return np.exp(b),lo,hi
rng=np.random.default_rng(99); rows=[];like=[]
for s in ORDER:
    F=json.load(open(f'{R}/cache/{s}/frozen_{s}.json')) if os.path.exists(f'{R}/cache/{s}/frozen_{s}.json') else None; c=NEW[s]; perm=None
    for w in ('W10','P2'):
        r=dict(site=s,name=c['name'],window=w,failure=c['failure_utc'],earthquake=c['earthquake'],volume_million_m3=c['volume_m3'] and c['volume_m3']/1e6,area_km2=c['area_km2'],kind=c['kind'],ground=c['ground'],size_class=c['size_class'],outline_source=c['outline_source'],motion_known_before=c['motion_known_before'])
        p=f'{R}/cache/{s}/res_{s}_{w}.json'
        if F is None or not os.path.exists(p): r['status']='run failed: '+('no frozen file' if F is None else 'no result'); rows.append(r); continue
        q=json.load(open(p)); d=sorted({(k.split('|')[1],i['date']) for k,v in F['windows'].items() if k.startswith(w+'|') for h in v for i in h}); r.update(first_image=min([x[1] for x in d],default=''),last_image=max([x[1] for x in d],default=''),images=len(d),sensors='+'.join(sorted({x[0] for x in d})),like_slopes_chosen=len(F['like']),like_tolerance=F['like_tolerance'],status=why(q))
        if q:
            r.update(speed_m_yr=q['v'],range5_m_yr=q['lo'],range95_m_yr=q['hi'],percentile_among_like=q['percentile'],like_n=q['like_n'],like_median_m_yr=q['like_median'],like_p95_m_yr=q['like_p95'],stable_n=q['stable_n'],stable_ground_sd_m_yr=q['stable_sd'],stable_ground_abs_p95_m_yr=q['stable_absp95'],smallest_visible_creep_m_yr=q['smallest_visible'],case_pairs=q['case_pairs'],pairs=q['pairs'],mean_years=q['mean_years'],patches_tracked_share=q['case_chip_share'])
            if np.isfinite(q['v']): r.update(above95=q['above95'],above95_and_visible=bool(q['above95'] and q['v']>q['smallest_visible']))
            n=len(F['like']); perm=rng.permutation(n) if perm is None else perm; v=np.array(q['speeds'][1:1+n],float); r['like_above95']=int((v>q['like_p95']).sum()); like+=[(s,w,f'{s}_L{perm[i]:03d}',round(v[i],3)) for i in range(n) if np.isfinite(v[i])]
            for x,y in (q.get('by_sensor') or {}).items():
                if y: r[f'{x}_speed'],r[f'{x}_percentile']=y['v'],y['percentile']
        rows.append(r)
D=pd.DataFrame(rows); D.round(3).to_csv(OUT+'/speeds.csv',index=False); pd.DataFrame(like,columns=['site','window','anonymous_id','speed_m_yr']).sort_values(['site','window','anonymous_id']).to_csv(OUT+'/like_slope_speeds.csv',index=False)
W=D[(D.window=='W10')&~D.earthquake]; U=W[W.status=='usable'].copy(); E=D[(D.window=='W10')&D.earthquake&(D.status=='usable')]
# first run, as published
f=pd.read_csv(FIRST+'/tables/speeds.csv'); f=f[(f.window=='W10')&(f.status=='usable')]; fl=pd.read_csv(FIRST+'/tables/like_slope_speeds.csv'); fl=fl[fl.window=='W10']; f=f.assign(above95=f.above95.astype(str)=='True'); f['above95_and_visible']=f.above95&(f.speed_m_yr>f.smallest_visible_creep_m_yr); f['like_above95']=[int((fl[fl.site==s].speed_m_yr>p+1e-3).sum()) for s,p in zip(f.site,f.like_p95_m_yr)]
T=[]
def line(tag,k,n,note=''): lo,hi=cp(k,n); T.append(dict(score=tag,above=int(k),usable=int(n),share=k/n if n else np.nan,low95=lo,high95=hi,note=note)); return T[-1]
b=lambda x:x.astype(bool).sum()
M=line('main: new failures, W10, above own like slopes 95th percentile',b(U.above95),len(U)); sh=M['share']
verdict='useful' if len(U)>=15 and sh>=.4 and M['low95']>.15 else 'drop' if sh<.2 else 'undecided'; T[-1]['note']='VERDICT: '+verdict
line('stricter: also above the smallest visible creep',b(U.above95_and_visible),len(U)); line('both runs pooled',b(U.above95)+b(f.above95),len(U)+len(f)); line('both runs pooled, stricter',b(U.above95_and_visible)+b(f.above95_and_visible),len(U)+len(f))
for col in ('kind','size_class','ground'):
    for g,x in U.groupby(col): line(f'{col}: {g}',b(x.above95),len(x))
kii=['akatani_2011','akatanieast_2011','nagatono_2011','ui_2011','kuridaira_2011']; x=U[U.site.isin(kii)]
if len(x): first=[s for s in ORDER if s in set(x.site)][0]; y=U[~U.site.isin(kii)|(U.site==first)]; line('one storm cluster in Japan counted once',b(y.above95),len(y),f'kept {first}, first in the random order')
y=U[U.like_n>=50]; line('only failures with 50 or more like slopes measured',b(y.above95),len(y)); y=U[~U.outline_source.str.startswith('drawn here')]; line('only published or packet outlines',b(y.above95),len(y))
y=U[U.motion_known_before.str.startswith('yes')|U.motion_known_before.str.contains('known')]; line('motion or an old slide known before',b(y.above95),len(y)); y=U.drop(y.index); line('no motion known before (as far as found)',b(y.above95),len(y))
line('earthquake failures, apart',b(E.above95) if len(E) else 0,len(E))
S=pd.DataFrame(T); S.round(4).to_csv(OUT+'/scores.csv',index=False)
o=[]
for tag,x in (('new failures',U),('both runs',pd.concat([U,f]))): a,lo,hi=oddsratio(list(zip(x.above95.astype(bool).astype(int),x.like_above95,x.like_n))); o.append(dict(group=tag,odds_ratio=a,low95=lo,high95=hi,failures=len(x),like_slopes=int(x.like_n.sum())))
pd.DataFrame(o).round(3).to_csv(OUT+'/odds_ratio.csv',index=False)
P=D[(D.window=='P2')&~D.earthquake&(D.status=='usable')].set_index('site'); J=U.set_index('site')[['name','above95','percentile_among_like','speed_m_yr','like_p95_m_yr']].join(P[['above95','percentile_among_like','speed_m_yr','like_p95_m_yr']],rsuffix='_P2',how='inner'); J.round(3).to_csv(OUT+'/w10_against_p2.csv')
Wl=[]
for tag,r in (('main',M),('stricter',T[1]),('both runs',T[2])):
    for z,p in (('best estimate',r['share']),('low end',r['low95']),('high end',r['high95'])): Wl.append(dict(score=tag,estimate=z,chance_true_one_is_flagged=p,flagged_in_1000=.05*999+p,flagged_per_true_one=(.05*999+p)/p if p>0 else np.inf))
pd.DataFrame(Wl).round(3).to_csv(OUT+'/watch_list.csv',index=False)
j=dict(verdict=verdict,tried=len(W),usable=len(U),luck_chance_of_this_many=float(binom.sf(M['above']-1,len(U),.05)) if len(U) else None,above=U[U.above95.astype(bool)].site.tolist(),above_strict=U[U.above95_and_visible.astype(bool)].site.tolist(),not_usable={s:t for s,t in zip(W.site,W.status) if t!='usable'},p2_both_usable=len(J),above_W10_with_P2=int(b(J.above95)),above_both=int((J.above95.astype(bool)&J.above95_P2.astype(bool)).sum()),above_P2=int(b(J.above95_P2)))
json.dump(j,open(OUT+'/summary.json','w'),indent=1); print(S.round(3).to_string()); print(pd.DataFrame(o)); print(json.dumps(j,indent=1)); print(pd.DataFrame(Wl).round(2).to_string())
