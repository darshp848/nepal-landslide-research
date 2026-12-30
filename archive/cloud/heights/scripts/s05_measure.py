"""Step 5: measure every case pair blind. The scar and its like slopes get random codes in shuffled order; the key is written to a separate file.
Nothing about height change is printed. usage: s05_measure.py shard nshards"""
from measure import *
from s03_controls import failures_near
import pandas as pd
def footprints(id,d,K):
    st=K[id]['scar']['st']; F=[(wkt.loads(d['src']),st['az'])]+[(wkt.loads(c['poly']),c['az']) for c in K[id]['scar']['controls']]
    rng=np.random.default_rng(int(hashlib.sha256((id+'blind').encode()).hexdigest()[:12],16)); o=rng.permutation(len(F))
    return [F[i] for i in o],[f'{id}#{j:03d}' for j in range(len(F))],o   # code j holds footprint o[j]; 0 is the scar
if __name__=='__main__':
    k,nk=int(sys.argv[1]),int(sys.argv[2]); S=parts('sites'); K=parts('controls'); C=json.load(open(WORK+'candidates.json'))
    FZ=json.load(open(RES+'tables/frozen_cases.json')); os.makedirs(WORK+'blind',exist_ok=True)
    for id in FZ['measure'][k::nk]:
        f=WORK+f'blind/{id}.json'
        if os.path.exists(f): continue
        t=time.time(); d=S[id]; T=pickle.load(open(WORK+f'terrain/{id}.pkl','rb')); src=wkt.loads(d['src'])
        F,codes,o=footprints(id,d,K); json.dump({codes[j]:int(o[j]) for j in range(len(F))},open(WORK+f'blind/{id}.key.json','w'))
        excl=failures_near(C,src.centroid,T['z'].shape,T)|mask(src.buffer(200),T['tr'],T['z'].shape)
        try: pr=Pair(d['pair'],T,excl); info=pr.align()
        except Exception as e: print(id,'failed',repr(e)[:150],flush=True); json.dump(dict(id=id,info=None,why='read error'),open(f,'w')); continue
        if info is None: json.dump(dict(id=id,info=None,why='alignment failed'),open(f,'w')); print(id,'alignment failed',flush=True); continue
        rows=[dict(code=c,h=pr.heights(p),d=pr.slide(p,a)) for c,(p,a) in zip(codes,F)]
        m=pr.icefree&~pr.excl8&(pr.slope8>=30)&np.isfinite(pr.dh); x=pr.dh[m]
        R=dict(id=id,info=info,rows=rows,steep_stable=dict(n=int(m.sum()),median=float(np.median(x)) if m.sum()>200 else None,nmad=float(nmad(x)) if m.sum()>200 else None),planted={})
        # how well could this very pair show a change? plant on up to 20 separate like slopes (never the scar)
        rng=np.random.default_rng(11); got=[]
        for j in rng.permutation(len(F)):
            if o[j]!=0 and len(got)<20 and all(F[j][0].distance(F[i][0])>60 for i in got): got.append(int(j))
        R['pick']=[codes[j] for j in got]
        for kind,h in(('height',5),('shift',3)):
            z=pr.plant([(F[j][0],F[j][1],kind,h) for j in got])
            if pr.align(z,shifts=kind=='shift') is None: continue
            R['planted'][f'{kind}{h}']=[dict(h=pr.heights(F[j][0]) if kind=='height' else None,d=pr.slide(*F[j]) if kind=='shift' else None) for j in got]
        json.dump(R,open(f,'w')); print(id,'done; aligned on',info['stable_kind'],'spread',round(info['nmad_after'],2),'m;',len(F),'footprints;',round(time.time()-t),'s',flush=True); del pr
    print('DONE')
