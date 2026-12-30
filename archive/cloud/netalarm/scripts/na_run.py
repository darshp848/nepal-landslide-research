# Step 2: the unchanged software on every case with three or more usable stations. Run from results/. Writes netalarm/case_runs.csv
exec(open('netalarm/scripts/na_cases.py').read().split("\nif __name__")[0])
def caught(L,t,terr,strict=False):
    """first level 1 that counts, or None"""
    lo=0 if strict else -max(60,terr); w=120 if strict else max(120,terr)
    return next((l for l in L if lo<=l['now']-t<=300 and abs(l['t0']-t)<=w),None)
def cause(name,centre,st,F,t,L):
    """why there was no level 1: tests in the order of recipe.txt"""
    F={code(s):F[code(s)] for s in st}; c=np.zeros(180,int)
    for f in F.values():
        i=int(t-f.t0); o=f.col('ok')[i:i+180]; c[:len(o)]+=o
    if (c<3).mean()>.5: return 'gap',''
    if any(l['now']>=t-60 for l in L): return 'late or wrong start',''
    net=network(name,centre,st); ru=rule_for(net,RULE); N=XP.judgements(net,RULE,F,t-1500,t+302); D=ru.decide
    from valleyalarm.engine import Engine
    e=Engine(net,ru,simulated=False,features=F); mx=[0,0]
    for now in range(int(np.ceil(t/2)*2),int(t)+301,10):
        o=e.picks(now)[0]; mx=[max(mx[0],sum(q.kind=='lp' for q in o)),max(mx[1],sum(q.kind=='hf' for q in o))]
    note=f'most stations with slow / fast signals: {mx[0]} / {mx[1]} of {len(st)}'
    N=[(now,p) for now,p in N if t<=now<=t+300]
    if not N: return 'too few stations hear it',note
    W=[(len(e.judge(p,now)),now,p) for now,p in N]; k,now,p=min(W,key=lambda q:(q[0],q[1])); why=e.judge(p,now); j='; '.join(why)
    note+=f' | best tick {now-t:.0f} s: {j or "no objection"} | {float(dist_km(p.lat,p.lon,*TRUE)):.0f} km off'
    for c_,keys in (('position step',('agree on time','long-period push on','no long-period','short-period shaking on','outside the watched','position too uncertain')),('taken for passing waves or a distant quake',('grew too slowly','far too little')),('taken for a near earthquake',('too much short-period',)),('push too weak or too strong',('push',))):
        if any(x in j for x in keys): return c_,note
    return 'agreed, but not for 10 s',note
def one(r,p):
    global TRUE
    t=U(r.time_utc).timestamp; st=p['stations']; F=p['F']; TRUE=(r.lat,r.lon); o=dict(case=r.case,place=r.place,time_utc=r.time_utc,time_error_s=r.time_error_s,lat=r.lat,lon=r.lon,volume_Mm3=r.volume_Mm3,set='development' if r.case in DEV else 'seen' if r.case in SEEN else 'new',usable=len(st),stations=' '.join(f"{s['net']}.{s['sta']}" for s in st),km=' '.join(str(round(s['km'])) for s in st))
    if len(st)<3: return o
    k=sorted(s['km'] for s in st); o.update(nearest_km=k[0],third_km=k[2]); cen=shift(r.lat,r.lon,[20261224,int(r.case)]); o['centre']=f'{cen[0]:.3f} {cen[1]:.3f}'
    for n in range(3,9):
        if n>len(st): break
        L=level1(run(r.case,cen,st[:n],F,t-1500,t+880)); c=caught(L,t,r.time_error_s); o[f'n{n}']=c is not None
        for lab in (['a'] if n==len(st) else [])+(['b'] if n==3 else []):
            o.update({lab+'_caught':c is not None,lab+'_caught_strict':caught(L,t,0,True) is not None,lab+'_delay_s':c and round(c['now']-t),lab+'_error_km':c and round(float(dist_km(c['lat'],c['lon'],r.lat,r.lon)),1),lab+'_r90_km':c and c['r90_km'],lab+'_cancelled':bool(c and c['cancelled']),lab+'_other_level1':len(L)-(c is not None)})
            o[lab+'_cause'],o[lab+'_note']=('','') if c else cause(r.case,cen,st[:n],F,t,L)
    o['shifts_caught_of_10']=int(o['a_caught'])+sum(caught(level1(run(r.case,shift(r.lat,r.lon,[20261224,int(r.case),i]),st,F,t-1500,t+880)),t,r.time_error_s) is not None for i in range(1,10))
    return o
if __name__=='__main__':
    P=pickle.load(open(C+'/cases.pkl','rb')); R=[]
    for r in X.itertuples():
        o=one(r,P[r.case]); R.append(o); print(o['case'],o['place'][:24],o['volume_Mm3'],o['set'],o['usable'],o.get('a_caught'),o.get('a_delay_s'),o.get('a_error_km'),'| b',o.get('b_caught'),'| shifts',o.get('shifts_caught_of_10'),'|',o.get('a_cause'),flush=True)
        pd.DataFrame(R).to_csv('netalarm/case_runs.csv',index=False)
