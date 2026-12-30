# Rule C on the same random days (near station only). Run from results/. Saves .cache/nq/days_c.jsonl
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_rulec.py').read().split("\nif __name__")[0])
if __name__=='__main__':
    D={d['name']:d for d in pairs()}; L=[json.loads(l) for l in open(C+'/days.jsonl')]; L=[x for x in L if x['live_h']>=20]
    fn=C+'/days_c.jsonl'; done={(json.loads(l)['pair'],json.loads(l)['day']) for l in open(fn)} if os.path.exists(fn) else set(); lock=threading.Lock(); out=open(fn,'a')
    def go(x):
        if (x['pair'],x['day']) in done: return 0
        t=U(x['day']).timestamp
        try: o=rulec(D[x['pair']]['near'],t-4500,t+86400,t)
        except Exception as e: o=None; print('ERR',x['pair'],x['day'],repr(e)[:90],flush=True)
        r=dict(pair=x['pair'],day=x['day'],ok=o is not None)
        if o: r.update(sr=o['sr'],live_h=round(min(o['live_s'],86400)/3600,2),alarms=[a for a in o['alarms'] if t<=a['alarm']<t+86400],hours_lp=o['hours_lp'],hours_sp=o['hours_sp'])
        with lock: out.write(json.dumps(r)+'\n'); out.flush()
        return 1
    import random; random.Random(1).shuffle(L)
    with cf.ThreadPoolExecutor(7) as ex: print('days',sum(ex.map(go,L)),flush=True)
