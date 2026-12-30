# Step 4: the 359 earthquakes of notquake on the network of the case with the same near station. Run from results/. Writes netalarm/quake_runs.csv
import sys
exec(open('netalarm/scripts/na_quiet.py').read().split("\nif __name__")[0])
W=pd.read_csv(NC+'/world.csv').drop_duplicates('id').set_index('id')
def job(a):
    q,n=a; e=W.loc[q['id']]; t=U(q['time']).timestamp; d=float(dist_km(n['centre'][0],n['centre'][1],e.latitude,e.longitude)); p=t+float(ptime(d/111.19)); F={}
    o=dict(id=q['id'],time=q['time'],mag=q['mag'],place=q['place'],case=n['case'],network=n['place'],km=round(d),nearest_station_km=round(min(float(dist_km(s['lat'],s['lon'],e.latitude,e.longitude)) for s in n['stations'])))
    with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(lambda s:feats(s,p-3690,p+3700,p),n['stations']))
    F={code(s):f for s,f in zip(n['stations'],R) if f is not None and not isinstance(f,str)}; st=[s for s in n['stations'] if code(s) in F and ok_at(F[code(s)],p-90)]; o['usable']=len(st)
    if len(st)<3: return o
    for lab,S in (('a',st),('b',st[:3])):
        L=[l for l in level1(run(n['case'],n['centre'],S,F,p-1200,p+3600)) if l['now']>=p-90]; o[lab+'_raised']=len(L)>0
        if L: o.update({lab+'_after_P_s':round(L[0]['now']-p),lab+'_cancelled':L[0]['cancelled'] is not None,lab+'_off_km':round(float(dist_km(L[0]['lat'],L[0]['lon'],e.latitude,e.longitude))),lab+'_index':L[0]['index']})
    return o
if __name__=='__main__':
    Q=pd.read_csv('notquake/quakes.csv').to_dict('records'); P=pickle.load(open(C+'/cases.pkl','rb')); PK=pickle.load(open(NC+'/picks.pkl','rb')); J=[]; no=0
    for q in Q:
        near=q['pair'].split('+')[0]; c=[k for k,p in PK.items() if p['near'] is not None and p['near'][0]['net']+'.'+p['near'][0]['sta']==near and len(P[k]['stations'])>=3]
        if not c: no+=1; continue
        k=min(c,key=lambda k:abs(U(X[X.case==k].time_utc.iloc[0]).timestamp-U(q['time']).timestamp)); r=X[X.case==k].iloc[0]
        J.append((q,dict(case=int(k),place=r.place,centre=shift(r.lat,r.lon,[20261224,int(k)]),stations=P[k]['stations'])))
    print(len(Q),'quakes;',no,'at places without a three-station network;',len(J),'to run',flush=True)
    ctx=mp.get_context('fork'); sem={d:ctx.Semaphore(2) for d in DC}; R=[]
    with ctx.Pool(2,init,(sem,)) as pool:
        for i,o in enumerate(pool.imap_unordered(job,J)):
            R.append(o)
            if i%25==24: print(i+1,'done, usable',sum(x['usable']>=3 for x in R),flush=True)
    pd.DataFrame(R).to_csv('netalarm/quake_runs.csv',index=False)
