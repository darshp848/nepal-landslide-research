"""Primary and secondary measures of protocol part 2; writes cases.csv, results.csv, stats.json."""
import json,csv,sys,os,numpy as np; from scipy.stats import beta
F='./work/fvc/'; OUT=os.environ.get('FV_OUT',F+'out/'); R=json.load(open(F+'work/cases_s4.json')); RES=json.load(open(F+'out/results_raw.json')); SEED=20261224; NB=10000
G={r['id']:json.load(open(f"{F}geom/{r['id']}.json")) for r in R if not r['failed_step']}; NF={i:(json.load(open(f'{F}maps/{i}.json')) if os.path.exists(f'{F}maps/{i}.json') else {}) for i in G}
def cp(k,n): return [0. if k==0 else float(beta.ppf(.025,k,n-k+1)),1. if k==n else float(beta.ppf(.975,k+1,n-k))] if n else [None,None]
def pb_tail(p,k):
    d=np.array([1.]); 
    for q in p: d=np.convolve(d,[1-q,q])
    return float(d[k:].sum())
def boot(a): a=np.asarray(a,float); g=np.random.default_rng(SEED); i=g.integers(0,len(a),(NB,len(a))); return [float(x) for x in np.percentile(a[i].mean(1),[2.5,97.5])]
for r in R:   # S5-S7
    if r['failed_step']: continue
    i=r['id']; J=G[i]; r['frames_used']=' '.join(J['use']); r['best_s5_share']=max([v.get('s5') or 0 for v in J['frames'].values()],default=0)
    if not J['use']: r['failed_step']='S5'; r['reason']='no frame sees at least 25 %% of the outline out of layover/shadow with sensitivity >= 0.3 (best %.0f %%)'%(100*r['best_s5_share']); continue
    c=RES[i]['case']['0']; r['measured_share']=round(c['measurable_share_A'],3); r['n_controls']=len(RES[i]['controls'])
    r['mean_coherence_outline']=' '.join(f"{f[:4]}:{v['coh_outline']}" for f,v in NF[i].items() if isinstance(v,dict)); r['mean_coherence_steep_window']=' '.join(f"{f[:4]}:{v['coh_steep']}" for f,v in NF[i].items() if isinstance(v,dict))
    if not c['measurable']: r['failed_step']='S6'; r['reason']='only %.0f %% of the outline has 100 usable pairs'%(100*c['measurable_share_A'])
    elif r['n_controls']<10: r['failed_step']='S7'; r['reason']=f"only {r['n_controls']} matched controls"
for r in R:
    r['visible']=None if not r['in_denominator'] or r['failed_step']=='S4' else r['failed_step'] in (None,'S7'); c=RES.get(r['id'],{}).get('case',{}).get('0'); r['watch_listed']=c['flagged'] if c and r['visible'] else None; r['watch_listed_loose']=c['flagged_loose'] if c and r['visible'] else None; r['rate_cm_yr']=c['rate_A'] if c and r['visible'] else None
    r['used_in_comparison']=r['failed_step'] is None
def block(ids,k='0',key='flagged',meas='measurable',RES=RES):
    a=[];p=[];n=0;fc=[]
    for i in ids:
        c=RES[i]['case'][k]
        if not c[meas]: continue
        q=[x['s'][k][key] for x in RES[i]['controls'] if x['s'][k][meas]]
        if len(q)<10: continue
        a.append(c[key]-np.mean(q)); p.append((sum(q)+c[key])/(len(q)+1)); fc.append(bool(c[key])); n+=len(q)
    if not a: return dict(n_cases=0)
    return dict(n_cases=len(a),cases_flagged=sum(fc),case_share=float(np.mean(fc)),case_share_exact95=cp(sum(fc),len(fc)),n_controls=n,control_share=float(np.mean(fc)-np.mean(a)),D=float(np.mean(a)),D95=boot(a),chance_of_at_least_this_many=pb_tail(p,sum(fc)))
def pct(i,k='0',key='rate_A',RES=RES):
    c=RES[i]['case'][k]; v=c[key]; q=np.array([x['s'][k][key] for x in RES[i]['controls'] if x['s'][k]['measurable'] and x['s'][k][key] is not None],float)
    return None if v is None or len(q)<10 or not c['measurable'] else float(100*((q<v).mean()+.5*(q==v).mean()))
use=[r['id'] for r in R if r['used_in_comparison']]; mat={r['id']:r['material'] for r in R}; trig={r['id']:r['trigger'] for r in R}
grp={'rock':[i for i in use if mat[i]=='rock'],'all':use,'ice':[i for i in use if mat[i]=='ice'],'soil/debris':[i for i in use if mat[i]=='soil/debris'],'volcanic flank':[i for i in use if mat[i]=='volcanic flank'],'rock, no rain or earthquake':[i for i in use if mat[i]=='rock' and trig[i] not in('rain','earthquake')]}
S={}
for g,ids in grp.items():
    s=dict(primary=block(ids),loose=block(ids,key='flagged_loose'),reversed=block(ids,key='reversed'),reversed_loose=block(ids,key='reversed_loose'),placebo_1yr=block(ids,'1'),placebo_2yr=block(ids,'2'),A_or_C=block(ids,meas='measurable_AorC'))
    for nm,key in (('rate','rate_A'),('change','change')):
        for k in '012':
            q=[x for x in (pct(i,k,key) for i in ids) if x is not None]; s[f'percentile_{nm}_{k}']=dict(n=len(q),mean=float(np.mean(q)),ci95=boot(q),values=[round(x,1) for x in q]) if q else dict(n=0)
    S[g]=s
AC=json.load(open(F+'out/results_AC_raw.json')); uac=[i for i in AC if AC[i]['case']['0']['measurable'] and len(AC[i]['controls'])>=10]; S['map_A_or_C']={}   # listed secondary measure (5)
for g,ids in (('rock',[i for i in uac if mat[i]=='rock']),('all',uac),('not rock',[i for i in uac if mat[i]!='rock'])):
    q=[x for x in (pct(i,'0','rate_C',AC) for i in ids) if x is not None]
    S['map_A_or_C'][g]=dict(primary=block(ids,RES=AC),loose=block(ids,key='flagged_loose',RES=AC),reversed=block(ids,key='reversed',RES=AC),reversed_loose=block(ids,key='reversed_loose',RES=AC),placebo_1yr=block(ids,'1',RES=AC),placebo_2yr=block(ids,'2',RES=AC),percentile_rate_C=dict(n=len(q),mean=float(np.mean(q)),ci95=boot(q)) if q else {},ids=ids,flagged_ids=[i for i in ids if AC[i]['case']['0']['flagged']],loose_ids=[i for i in ids if AC[i]['case']['0']['flagged_loose']])
D=[r for r in R if r['in_denominator']]; V={}
for g in ('rock','ice','soil/debris','volcanic flank','all'):
    d=[r for r in D if g in('all',r['material'])]; q=[r for r in d if r['visible'] is not None]; v=sum(r['visible'] for r in q); fl=sum(bool(r['watch_listed']) for r in q); V[g]=dict(denominator=len(d),place_not_certain=len(d)-len(q),judged=len(q),visible=v,not_seen=len(q)-v,not_seen_share=1-v/len(q),not_seen_exact95=cp(len(q)-v,len(q)),by_step={s:sum(r['failed_step']==s for r in q) for s in('S3','S5','S6')},no_frame=sum(r['failed_step']=='S3' and r['frames_covering']==0 for r in q),flagged=fl,flagged_loose=sum(bool(r['watch_listed_loose']) for r in q),missed=v-fl,flagged_share_of_judged=fl/len(q))
S['visibility']=V; w={nm:sum(RES[i]['window']['0'][nm] for i in RES) for nm in ('flagged','reversed','flagged_loose','reversed_loose')}; w['windows']=len(RES); S['window_clusters']=w
p=S['rock']['primary']; fs=V['rock']['flagged_share_of_judged']
S['verdict']=('no measurable rock case' if not p['n_cases'] else 'HELPS' if p['D95'][0]>0 and fs>=.25 else 'DOES NOT HELP' if p['D95'][1]<.2 or fs<.10 else 'UNDECIDED')
json.dump(S,open(OUT+'stats.json','w'),indent=1)
for r in R: r['percentile_among_controls']=pct(r['id']) if r['used_in_comparison'] else None; ac=AC.get(r['id'],{}); a0=ac.get('case',{}).get('0'); r['measured_share_A_or_C']=round(a0['measurable_share'],3) if a0 and r['failed_step']!='S5' else None; r['in_A_or_C_comparison']=r['id'] in uac; r['watch_listed_A_or_C']=a0['flagged'] if r['id'] in uac else None
cols=['id','name','country','date','cutoff','material','trigger','volume_m3','lat','lon','outline_km2','outline_source','position_source','in_denominator','failed_step','reason','visible','used_in_comparison','watch_listed','watch_listed_loose','rate_cm_yr','percentile_among_controls','n_controls','frames_covering','frames_S3','frames_used','best_s5_share','measured_share','mean_coherence_outline','mean_coherence_steep_window','measured_share_A_or_C','in_A_or_C_comparison','watch_listed_A_or_C']
f2=lambda x: round(x,3) if isinstance(x,float) else x
with open(OUT+'cases.csv','w',newline='') as f: w_=csv.DictWriter(f,cols,extrasaction='ignore'); w_.writeheader(); [w_.writerow({k:(f2(v) if k not in('lat','lon') else round(v,4) if v is not None else None) for k,v in r.items() if k in cols}) for r in sorted(R,key=lambda r:(not r['in_denominator'],r['failed_step'] or '',r['id']))]
rc=['case_id','material','role','control_no','cutoff_offset_years','lon','lat','mean_slope_deg','aspect_deg','elevation_m','glacier_share','match_widened','npx','measurable','measurable_share_A','flagged','flagged_px','flagged_loose','reversed','reversed_loose','rate_A','sigma_A','rate_C','change']
with open(OUT+'results.csv','w',newline='') as f:
    w_=csv.DictWriter(f,rc,extrasaction='ignore'); w_.writeheader()
    for i,X in RES.items():
        J=G[i]; o=next(r for r in R if r['id']==i)
        for k in '012':
            w_.writerow({**{a:f2(b) for a,b in X['case'][k].items()},'case_id':i,'material':mat[i],'role':'failed slope' if k=='0' else 'placebo date, failed slope','control_no':'','cutoff_offset_years':-int(k),'lon':o['lon'],'lat':o['lat'],'mean_slope_deg':round(J['slope'],1),'aspect_deg':round(J['aspect']),'elevation_m':round(J['elev']),'glacier_share':round(J['glac'],2)})
            for n,x in enumerate(X['controls']): w_.writerow({**{a:f2(b) for a,b in x['s'][k].items()},'case_id':i,'material':mat[i],'role':'control' if k=='0' else 'placebo date, control','control_no':n+1,'cutoff_offset_years':-int(k),'lon':round(x['lon'],4),'lat':round(x['lat'],4),'mean_slope_deg':round(x['slope'],1),'aspect_deg':round(x['aspect']),'elevation_m':round(x['elev']),'glacier_share':round(x['glac'],2),'match_widened':x['widen']>1})
if __name__=='__main__':
    print('VERDICT',S['verdict']); print(json.dumps(V,indent=0)); print(w)
    for g in S:
        if g=='map_A_or_C': [print('== A or C',a,k,v) for a in S[g] for k,v in S[g][a].items()]
        if g in grp: print('==',g); [print('  ',k,{a:(round(b,3) if isinstance(b,float) else [round(x,3) for x in b] if isinstance(b,list) and b and isinstance(b[0],float) else b) for a,b in v.items()}) for k,v in S[g].items()]
