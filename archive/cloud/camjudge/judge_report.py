"""Counts for camjudge, from the raw run files. Uses the changed version's own scripts/trials.py summary() for both versions (as its score.py does)."""
import json,glob,os,sys,copy; N='./work/camrun/camjob/new/slopecam/'; sys.dont_write_bytecode=True; sys.path[:0]=[N,N+'scripts']; from trials import summary
import statistics as st
D='./work/camrun/judge/'; O={}
for v in ('new','orig'):
    F=sorted(glob.glob(f'{D}{v}/j2_*.json')); 
    if not F: continue
    R={os.path.basename(f)[:-5]:json.load(open(f)) for f in F}; o=dict(runs={},false_episodes=[],missed=[],same_with_unrounded_hours=None); alt=True
    for n,r in R.items():
        s=summary(r,'main'); o['runs'][n]=dict(seed=r['seed'],km=r['dist']/1000,**s)
        nf=f'{D}new/{n}.json'
        if v=='orig' and os.path.exists(nf): q=copy.deepcopy(r); q['hours']=json.load(open(nf))['hours']; alt&=(json.dumps(summary(q,'main'))==json.dumps(s))
        ep=[];last=-99
        for l in r['logs']['main']:
            if l['state']=='MOVED':
                if l['t']-last>=24: ep.append([])
                ep[-1].append(l); last=l['t']
        assert len(ep)==s['false']
        for e in ep: o['false_episodes'].append(dict(scene=n,km=r['dist']/1000,first_day=int(e[0]['t']//24),last_day=int(e[-1]['t']//24),first_hour=round(e[0]['t']%24,1),pictures=len(e),zones_reported=sorted({l['zone'] for l in e}),zones_called_moved=sorted({z for l in e for z in l['moved']}),largest_move_cm=max(max((x[0]**2+x[1]**2)**.5 for x in [l['move'][z] for z in l['moved']] or [[0,0]]) for l in e)))
        L=r['logs']['main']; base={l['t']:set(l['moved']) for l in L}
        for b in r['trials']:
            hit=any(0<l['t']-b['t']<=24 and l['state']=='MOVED' and l['zone'] in r['truly'] and l['zone'] not in base.get(l['t'],set()) for l in b['logs']['main'])
            if not hit: o['missed'].append(dict(scene=n,km=r['dist']/1000,day=int(b['t']//24),usable_pictures=b['usable'],counts=b['usable']>=3,truly_moving_zones=r['truly'],states=[l['state'] for l in b['logs']['main'] if 0<l['t']-b['t']<=24],right_zone_in_moved_list=any(set(l['moved'])&set(r['truly']) for l in b['logs']['main'] if 0<l['t']-b['t']<=24)))
    if v=='orig': o['same_with_unrounded_hours']=alt
    o['marks']={}
    for km in (2,3):
        S=[s for s in o['runs'].values() if s['km']==km]; t=lambda k:sum(x[k] for x in S)
        if S: o['marks'][f'{km} km']=dict(runs=len(S),M1_found=t('found'),M1_trials=t('trials'),M1_pass=t('trials')>=10 and t('found')>=.9*t('trials'),all_found=t('all_found'),all_trials=t('all_trials'),M2_false_each_run=[x['false'] for x in S],M2_pass=all(x['false']<=1 for x in S),false_pictures=t('moved_pictures'),M3_said=t('hidden_said'),M3_hidden=t('hidden'),clear_wrong=t('clear_wrong'),clear=t('clear'),scatter_middle=round(st.median(x['scatter_med'] for x in S),2),scatter_worst=round(max(x['scatter_max'] for x in S),2),verdict_share=[round(x['verdict'],3) for x in S],wrong_zone_messages=t('wrong'))
    a=sum(s['hidden_said'] for s in o['runs'].values()); b=sum(s['hidden'] for s in o['runs'].values()); o['marks']['both']=dict(M3_said=a,M3_hidden=b,M3_pass=a>=.95*b,M4_pass=o['marks'].get('2 km',{}).get('scatter_middle',99)<=5); O[v]=o
json.dump(O,open(D+'camjudge_result.json','w'),indent=1); print(json.dumps({v:dict(marks=o['marks'],false=o['false_episodes'],missed=o['missed'],same=o['same_with_unrounded_hours']) for v,o in O.items()},indent=1))
