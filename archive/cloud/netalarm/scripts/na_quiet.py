# Step 3: random days on one network per place. Run from results/. Appends .cache/na/quiet.jsonl; can be stopped and started again.
import sys
exec(open('netalarm/scripts/na_run.py').read().split("\nif __name__")[0])
import multiprocessing as mp
AIM=480*86400
def epochs(s):
    fn=f"{NC}/resp/ep_{s['net']}_{s['sta']}_{s['loc']}_{s['cha']}_{s['dc']}.json"
    if os.path.exists(fn): return json.load(open(fn))
    b=NF.get(s['dc'],'station',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],level='channel',format='text')); o=[]
    for l in (b or b'').decode('utf8','ignore').splitlines():
        v=l.split('|')
        if l.startswith('#') or len(v)<16: continue
        o.append([max(U(v[15]).timestamp,U('2000-01-01').timestamp),min(U(v[16].strip()).timestamp if v[16].strip() else 9e9,U('2026-12-01').timestamp)])
    json.dump(o,open(fn,'w')); return o
def networks():
    P=pickle.load(open(C+'/cases.pkl','rb')); Q=[(r.case,r.lat,r.lon,r.time_utc,len(P[r.case]['stations']),r.place) for r in X.itertuples() if len(P[r.case]['stations'])>=3]
    G=[]                                            # places closer than 50 km are one place
    for q in Q:
        hit=[g for g in G if any(km(q[1],q[2],p[1],p[2])<50 for p in g)]
        for g in hit: G.remove(g)
        G.append(sum(hit,[])+[q])
    N=[]
    for g in G:
        q=max(g,key=lambda q:(q[4],q[3])); N.append(dict(case=int(q[0]),place=q[5],centre=shift(q[1],q[2],[20261224,int(q[0])]),lat=q[1],lon=q[2],stations=P[q[0]]['stations'],cases=sorted(int(p[0]) for p in g)))
    N.sort(key=lambda n:n['case'])
    A=pd.read_csv('notquake/cases_sealed.csv'); ct=[U(str(t)).timestamp for t in A.time_utc.dropna() if 'T' in str(t)]
    d0=int(U('2000-01-01').timestamp//86400); d1=int(U('2026-12-01').timestamp//86400); D=np.arange(d0,d1)*86400.
    for k,n in enumerate(N):
        op=np.zeros(len(D),int)
        for s in n['stations']:
            o=np.zeros(len(D),bool)
            for a,b in epochs(s): o|=(D-4600>=a)&(D+86400<=b)
            op+=o
        free=np.ones(len(D),bool)
        for c in ct: free&=np.abs(D+43200-c)>1.5*86400
        m=len(n['stations'])
        while m>3 and ((op>=m)&free).sum()<60: m-=1
        E=D[(op>=m)&free]; rng=np.random.default_rng([20261224,7,k]); n.update(k=k,need_open=m,eligible=len(E),days=[float(x) for x in rng.permutation(E)[:150]])
    return N
def init(sem):
    global GATE
    GATE=sem; NF.SEM=sem
def one_day(a):
    n,t=a; t=float(t); F={}; fail=[]
    with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(lambda s:feats(s,t-4500,t+86400,t+10),n['stations']))
    for s,f in zip(n['stations'],R):
        if f is None: continue
        if isinstance(f,str): fail.append(code(s)); continue
        F[code(s)]=f
    o=dict(k=n['k'],case=n['case'],place=n['place'],day=str(U(t))[:10],stations=len(F),fail=fail,live={},level1={})
    for m in range(3,len(n['stations'])+1):
        st=[s for s in n['stations'][:m] if code(s) in F]; o['live'][m],o['ok_mean_'+str(m)]=live({code(s):F[code(s)] for s in st},t,t+86400)
        o['level1'][m]=[l for l in level1(run(n['case'],n['centre'],st,F,t,t+86400))] if len(st)>=3 else []
    return o
if __name__=='__main__':
    N=networks(); fn=C+'/quiet.jsonl'; json.dump(N,open(C+'/networks.json','w'))
    seen=[json.loads(l) for l in open(fn)] if os.path.exists(fn) else []; done={(x['k'],x['day']) for x in seen}
    if len(sys.argv)>1 and sys.argv[1]=='list':
        for n in N: print(n['k'],n['case'],n['place'][:28],'stations',len(n['stations']),'open together at least',n['need_open'],'eligible days',n['eligible'])
        sys.exit()
    got={n['k']:0 for n in N}; tot=0; ptr={n['k']:0 for n in N}
    for x in seen: got[x['k']]+=x['live'][str(max(map(int,x['live'])))]>=43200; tot+=x['live'][str(max(map(int,x['live'])))]
    ctx=mp.get_context('fork'); sem={d:ctx.Semaphore(6) for d in DC}; out=open(fn,'a'); rnd=0
    with ctx.Pool(3,init,(sem,),maxtasksperchild=40) as pool:
        while tot<AIM and rnd<60:
            rnd+=1; todo=[n for n in N if got[n['k']]<rnd]
            for att in range(6):
                J=[]
                for n in todo:
                    while ptr[n['k']]<len(n['days']) and (n['k'],str(U(n['days'][ptr[n['k']]]))[:10]) in done: ptr[n['k']]+=1
                    if ptr[n['k']]<len(n['days']): J.append((n,n['days'][ptr[n['k']]])); ptr[n['k']]+=1
                if not J: break
                for o in pool.imap_unordered(one_day,J):
                    out.write(json.dumps(o)+'\n'); out.flush(); lv=o['live'][max(o['live'])]; tot+=lv; got[o['k']]+=lv>=43200
                todo=[n for n in todo if got[n['k']]<rnd]
                if not todo: break
            print('round',rnd,'live days',round(tot/86400,1),'networks short of a day:',len(todo),flush=True)
