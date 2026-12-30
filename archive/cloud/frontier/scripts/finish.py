# Fills the ideas table and frontier.md from the test results. Usage: python finish.py OUT_DIR WORK_DIR
import sys,json,csv,re,pandas as pd
OUT,W=sys.argv[1:3]
S=json.load(open(OUT+'/t1_summary.json')); A=S['T1b|both|all']; B=S['T1b|both|after strike-out']; P=pd.read_csv(OUT+'/t1_planted.csv'); P=P[P.rule=='T1b'].set_index('size').share*100
T=json.load(open(OUT+'/t4b_summary.json')); R=pd.read_csv(OUT+'/ranking.csv')
f=lambda x:f'{x:.0f}' if x>=9.95 else f'{x:.1f}'
mt=max(T['max_target'],int(pd.read_csv(OUT+'/t4_nights.csv').query("window!='TARGET'").target_stack_matches.max()))
ok4=T['per_year']<=12
t4b=f"Slid over {T['watch_days']:.0f} more days, day and night, it rang {T['alarms']} times: {f(T['per_year'])} a year ({f(T['lo'])}–{f(T['hi'])}), {'under' if ok4 else 'over'} my limit of 12."
E=dict(
 T1est=f"First rule missed the collapse. Second rule, made after seeing that: rings 35 s after collapse, catches {P[1.0]:.0f} % of full-size and {P[.1]:.0f} % of tenth-size planted copies, 0 of 68 nearby quakes flagged, {f(A['per_year'])} false alarms a year ({f(A['lo'])}-{f(A['hi'])}), {f(B['per_year'])} after checking the world quake list ({f(B['lo'])}-{f(B['hi'])})",
 T1v='LIVES',T1why=f"Tested here (T1, T1b). Signal is huge; the enemy is distant quakes and station gaps (both stations live {A['share_live']*100:.0f} % of the time). Lives only with a person or script checking the world list",T1t='1-4',
 T2est='55 US gauge pairs, 134 pair-years: joint silence 0.13 a year (0.07-0.20), single silence median 3.5 a year. 0 of 32 pairs jointly silent in two flood disasters',T2v='LIVES',
 T2why='Tested here (T2). Rare enough to act on, but it catches only flows that destroy gauges; ordinary floods do not trip it',
 T3est=f"Seismic flag alone about {f(A['per_year'])} a year; one gauge dropout a day on this river (published) gives a 2 % chance in 30 min, so about {A['per_year']*.5/24:.1f} chance pairings a year (inferred)",
 T4est=f"62 look-alikes in the last 9 h before 26 Aug. 2 of 148 ordinary nights as large (limit was 1 %); stricter rule: 0 of 148 nights, first true 2.6 h before; {T['alarms']} alarms in {T['watch_days']:.0f} watch days = {f(T['per_year'])} a year ({f(T['lo'])}-{f(T['hi'])}). Nothing before 10 Oct",
 T4v='LIVES' if ok4 else 'WEAK',T4why='Tested here (T4, T4b). The only idea that could give hours. One hit, one miss, and tuned on the hit, so the chance of working is put at 5 %',T4t='-155 (before collapse)',
 T4bk=f"At most {mt} matches in any 9 h on 148 nights and {T['days']} days, against 62 on the last night",T4bkwhy='Done here (T4, T4b). Shows the source was new or far weaker before; cheap to repeat for any slope near an open station')
exec(open(W+'/ideas_src.py').read())
rows=[[(re.sub(r'\{(\w+)\}',lambda m:str(E[m.group(1)]),c) if isinstance(c,str) else c) for c in r] for r in globals()['R']]
D=pd.DataFrame(rows,columns=COL); K=pd.read_csv(OUT+'/ranking.csv').set_index('id'); D['rank_of_survivor']=D.id.map(K['rank']).astype('Int64')
D.to_csv(OUT+'/ideas.csv',index=False)
n=D.verdict.value_counts(); print(n.to_dict(),'outside earth science',(D.outside_earth_science=='yes').sum(),'total',len(D))
K=K.sort_values('rank'); nm={4:'Desk rule: seismic desk phones flood desk',1:'Automatic "not an earthquake" alarm',29:'Small quakes that speed up',3:'Two keys: seismic flag, then a silent gauge',2:'Two silent gauges',19:'Machine sends, human cancels',17:'Break-wire siren upstream',34:'Register of near misses',16:'"Shakes or roars: climb"'}
al={29:'2.6 h before',16:'1–5'}
rk='\n'.join(f"| {int(k['rank'])} | {nm[i]} | {al.get(i,f'{k.alarm_min:g}')} | {k.p_mid*100:.0f} % | {k.share_top3*100:.0f} % |" for i,k in K.head(5).iterrows())
head='promising, not proven.' if ok4 else 'too many false alarms so far.'
M=dict(FIRST=f"{K.share_first[4]*100:.0f}",TOP3=f"{K.share_top3[4]*100:.0f}",NDEAD=n['DEAD'],NNEW=n['NOT NEW'],NWEAK=n['WEAK'],NLIVE=n['LIVES'],P1=f"{P[1.0]:.0f}",P01=f"{P[.1]:.0f}",P003=f"{P[.03]:.0f}",FA=f(A['per_year']),FALO=f(A['lo']),FAHI=f(A['hi']),FAN=A['n'],FAD=f"{A['live_days']:.0f}",FB=f(B['per_year']),FBLO=f(B['lo']),FBHI=f(B['hi']),UP=f"{A['share_live']*100:.0f}",T4HEAD=head,T4B=t4b,MAXT=mt,RANK=rk,FUSE=f"{A['per_year']*.5/24:.1f}")
s=open(W+'/frontier_src.md').read()
for k,v in M.items(): s=s.replace('{'+k+'}',str(v))
assert not re.search(r'\{[A-Z0-9]+\}',s),re.findall(r'\{[A-Z0-9]+\}',s)
open(OUT+'/frontier.md','w').write(s); print('words',len(s.split())); print(M)
