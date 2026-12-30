# Step 4b: quakes M4.5-7 in 4 distance bins and 4 size bins, each at a random case pair. Run from results/. Saves .cache/nq/quakes.jsonl
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_rulec.py').read().split("\nif __name__")[0])
W=pd.read_csv(C+'/world.csv'); W['t']=pd.to_datetime(W.time,format='ISO8601',utc=True).astype('int64')/(1e9 if pd.to_datetime(W.time[:1],format='ISO8601',utc=True).astype('int64').iloc[0]>1e17 else 1e6 if pd.to_datetime(W.time[:1],format='ISO8601',utc=True).astype('int64').iloc[0]>1e14 else 1e3)
DB=[(0,300),(300,1000),(1000,3000),(3000,20100)]; MB=[(4.5,5),(5,5.5),(5.5,6),(6,7.01)]
def dist(s,q): 
    p=np.pi/180; x=np.sin((q.latitude-s['lat'])*p/2)**2+np.cos(s['lat']*p)*np.cos(q.latitude*p)*np.sin((q.longitude-s['lon'])*p/2)**2; return 12742*np.arcsin(np.sqrt(x))
def one_quake(D,dk,cell,k,out,lock):
    rng=np.random.default_rng([20261225,cell,k]); lo,hi=DB[cell//4]; m0,m1=MB[cell%4]
    for _ in range(25):
        i=int(rng.integers(len(D))); d=D[i]; w=dk[i]; sel=np.flatnonzero((w>=lo)&(w<hi)&(W.mag.values>=m0)&(W.mag.values<m1)&INOP[i])
        if not len(sel): continue
        j=int(rng.choice(sel)); e=W.iloc[j]; p=e.t+ptime(w[j]/111.19); a=round(p)-90-4500; b=round(p)+3700
        try: q=evaluate(d,a,b,p)
        except Exception: q=None
        if q is None: continue
        q=q[0]
        if q['ok'][4500:].mean()<.95 or not q['ok'][4500:4500+1200].all(): continue
        r=dict(cell=cell,pair=d['name'],id=e.id,time=e.time,mag=float(e.mag),km=round(float(w[j])),place=e.place)
        for n in ('second_rule','low_limit_variant','rival'): r[n]=[int(x-4500-90) for x in T.alarms(q,*rule(n),start=4500)]      # seconds after the P arrival
        o=rulec(d['near'],a,b,p)
        if o is None: continue
        w=[x for x in o['alarms'] if -90<=x['alarm']-p<=3600]; r['rulec_noveto']=[round(x['alarm']-p) for x in w]; r['rulec']=[round(x['issued']-p) for x in w if x['kept']]; r['sr']=o['sr']
        with lock: out.write(json.dumps(r)+'\n'); out.flush()
        return 1
    return 0
if __name__=='__main__':
    D=pairs(); dk=[dist(d['near'],W).values for d in D]
    INOP=[np.logical_or.reduce([(W.t.values>a+9000)&(W.t.values<b-9000) for a,b in d['iv']]) for d in D]
    fn=C+'/quakes.jsonl'; done=len(open(fn).readlines()) if os.path.exists(fn) else 0; lock=threading.Lock(); out=open(fn,'a')
    J=[(c,k) for k in range(24) for c in range(16)]
    with cf.ThreadPoolExecutor(8) as ex: print('quakes',sum(ex.map(lambda a:one_quake(D,dk,a[0],a[1],out,lock),J)),flush=True)
