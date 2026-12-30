# Step 4a: random days on the same near + second stations. Run from results/. Saves .cache/nq/days.jsonl as it goes.
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_score.py').read().split("\nif __name__")[0])
import datetime as dt
def epochs(s):
    fn=f"{C}/resp/ep_{s['net']}_{s['sta']}_{s['loc']}_{s['cha']}_{s['dc']}.json"
    if os.path.exists(fn): return json.load(open(fn))
    b=get(s['dc'],'station',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],level='channel',format='text')); o=[]
    for l in (b or b'').decode('utf8','ignore').splitlines():
        v=l.split('|')
        if l.startswith('#') or len(v)<16: continue
        o.append([max(U(v[15]).timestamp,U('2000-01-01').timestamp),min(U(v[16].strip()).timestamp if v[16].strip() else 9e9,U('2026-12-01').timestamp)])
    json.dump(o,open(fn,'w')); return o
def pairs():
    P=pickle.load(open(C+'/picks.pkl','rb')); D={}
    for c,p in P.items():
        if p['near'] is None: continue
        n=p['near'][0]; s=p['sec'][0] if p['sec'] else None; k=n['net']+'.'+n['sta']+('+'+s['net']+'.'+s['sta'] if s else '')
        D.setdefault(k,dict(name=k,near=n,sec=s,cases=[]))['cases'].append(int(c))
    for d in D.values():
        a=epochs(d['near']); b=epochs(d['sec']) if d['sec'] else [[0,9e9]]
        d['iv']=[[max(x[0],y[0]),min(x[1],y[1])] for x in a for y in b if min(x[1],y[1])-max(x[0],y[0])>2*86400]
    return list(D.values())
def randtime(rng,iv,day=True):
    L=np.array([b-a-86400*1.2 for a,b in iv]); L=np.maximum(L,0); i=rng.choice(len(iv),p=L/L.sum()); t=iv[i][0]+4600+rng.uniform(0,L[i]); return (t//86400+1)*86400 if day else t
def evaluate(d,a,b,t):
    n=features(d['near'],a,b,t)
    if n is None or not alive_any(n): return None
    e=None
    if d['sec']:
        e=features(d['sec'],a,b,t)
        if e is None: return None
    k=tofeat(n); return T.combine(k,tofeat(e) if e else None),T.combine(k,None)
def alive_any(f): return bool(f['good'].mean()>.5)
def dayrun(d,rng,target,tries,seen,out,lock,ct):
    got=sum(1 for x in seen if x['pair']==d['name'] and x['live_h']>=20); done={x['day'] for x in seen if x['pair']==d['name']}
    for _ in range(tries):
        if got>=target: break
        t=randtime(rng,d['iv']); day=str(U(t))[:10]
        if day in done or any(abs(t+43200-c)<1.5*86400 for c in ct): continue
        done.add(day)
        try: q=evaluate(d,t-4500,t+86400,t)
        except Exception as e: q=None
        r=dict(pair=d['name'],day=day,live_h=0)
        if q:
            q,al=q; r['live_h']=round(float(q['ok'][4500:].sum())/3600,2)
            for n in ('second_rule','low_limit_variant','rival'): r[n]=[int(t-4500+i) for i in T.alarms(q,*rule(n),start=4500)]
            r['second_rule_alone']=[int(t-4500+i) for i in T.alarms(al,*rule('second_rule'),start=4500)]; r['live_alone_h']=round(float(al['ok'][4500:].sum())/3600,2)
        with lock: out.write(json.dumps(r)+'\n'); out.flush()
        if r['live_h']>=20: got+=1
    return d['name'],got
if __name__=='__main__':
    D=pairs(); fn=C+'/days.jsonl'; seen=[json.loads(l) for l in open(fn)] if os.path.exists(fn) else []; lock=threading.Lock(); out=open(fn,'a')
    ct=[U(t).timestamp for t in X.time_utc]; print(len(D),'station pairs',flush=True)
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda a:dayrun(a[1],np.random.default_rng(20261224+a[0]),14,40,seen,out,lock,ct),list(enumerate(D))): print(*r,flush=True)
