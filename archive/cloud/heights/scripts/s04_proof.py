"""Step 4: planted changes at sites that are not cases (old, pre-2010 avalanche surroundings). usage: s04_proof.py dev|proof"""
from measure import *
from score import *
import pandas as pd
role=sys.argv[1]; TAG=os.environ.get('HEIGHTS_TAG',''); PL=(('height',1),('height',2),('height',5),('shift',3)) if not TAG else (('shift',3),)
S=parts('sites'); K=parts('controls'); C=json.load(open(WORK+'candidates.json'))
from s03_controls import failures_near
NP=20
def rec(pr,poly,az,shift=True): return dict(h=pr.heights(poly),d=pr.slide(poly,az) if shift else None)
def main():
    fn=WORK+f'proof_{role}{TAG}.json'; out=json.load(open(fn)) if os.path.exists(fn) else {}
    k,nk=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,1); fn=fn.replace('.json',f'_{k}.json') if nk>1 else fn; out=json.load(open(fn)) if os.path.exists(fn) else {}
    for id,d in list(S.items())[k::nk] if nk==1 else [x for x in S.items() if x[1]['role']==role][k::nk]:
        if d['role']!=role or d['status']!='ok' or id in out or id not in K: continue
        t=time.time(); T=pickle.load(open(WORK+f'terrain/{id}.pkl','rb')); src=wkt.loads(d['src'])
        excl=failures_near(C,src.centroid,T['z'].shape,T)
        try: pr=Pair(d['pair'],T,excl)
        except Exception as e: print(id,'read failed',repr(e)[:200],flush=True); continue
        info=pr.align()
        if info is None: print(id,'alignment failed',flush=True); out[id]=dict(info=None); continue
        print(id,d['pair']['t1'],d['pair']['t2'],{k:(round(v,2) if isinstance(v,float) else v) for k,v in info.items()},round(time.time()-t),'s',flush=True)
        R=dict(info=info,pair={k:d['pair'][k] for k in('t1','t2','dt','tier','F','quality')},sets={})
        polys={n:[(wkt.loads(c['poly']),c['az']) for c in v['controls']] for n,v in K[id].items()}
        base={n:[rec(pr,p,a) for p,a in L] for n,L in polys.items()}
        # spread of the 8 m cells on steep, ice-free, never-failed ground
        m=pr.icefree&~pr.excl8&(pr.slope8>=30)&np.isfinite(pr.dh); x=pr.dh[m]
        R['steep_stable']=dict(n=int(m.sum()),median=float(np.median(x)) if m.sum()>200 else None,nmad=float(nmad(x)) if m.sum()>200 else None)
        rng=np.random.default_rng(7); pick={}
        for n in polys:   # planted slopes do not touch one another
            got=[]
            for i in rng.permutation(len(polys[n])):
                if len(got)<NP and all(polys[n][i][0].distance(polys[n][j][0])>60 for j in got): got.append(int(i))
            pick[n]=got
        for n in polys: R['sets'][n]=dict(n=len(polys[n]),level=max([c['level'] for c in K[id][n]['controls']],default=None),base=base[n],pick=pick[n],planted={})
        for kind,h in PL:
            for n in polys:
                if len(polys[n])<MIN_LIKE_SHIFT: continue
                z=pr.plant([(polys[n][i][0],polys[n][i][1],kind,h) for i in pick[n]])
                if pr.align(z,shifts=kind=='shift') is None: continue
                R['sets'][n]['planted'][f'{kind}{h}']=[rec(pr,*polys[n][i],shift=kind=='shift') for i in pick[n]]
        out[id]=R; json.dump(out,open(fn,'w')); del pr
        print('   ',round(time.time()-t),'s',{n:len(p) for n,p in polys.items()},flush=True)
    if nk==1: summarise(out)
def summarise(out):
    rows=[]
    for id,R in out.items():
        if not R.get('info'): continue
        for n,s in R['sets'].items():
            b=s['base']; hb=[x['h'] for x in b if x['h']['ok']]; db=[x['d'] for x in b if x['d']['ok']]
            e=dict(site=id,set=n,ground=n[:-3],size=int(n[-3:]),t1=R['pair']['t1'],t2=R['pair']['t2'],stable=R['info']['stable_kind'],like=s['n'],seen_h=len(hb),seen_d=len(db),up_med=np.median([x['up'] for x in hb]) if hb else None,low_med=np.median([x['low'] for x in hb]) if hb else None,
              up_nmad=nmad(np.array([x['up'] for x in hb])) if hb else None,diff_sd=float(np.std([x['low']-x['up'] for x in hb])) if hb else None,
              diff_nmad=nmad(np.array([x['low']-x['up'] for x in hb])) if hb else None,down_med=np.median([x['down'] for x in db]) if db else None,down_nmad=nmad(np.array([x['down'] for x in db])) if db else None)
            for key,pl in s['planted'].items():
                kind='height' if key.startswith('h') else 'shift'; f='h' if kind=='height' else 'd'; ns=nh=nm=0; err=[]
                for i,q in zip(s['pick'],pl):
                    if not (b[i][f] and b[i][f]['ok']): nm+=1; continue
                    if not q[f]['ok']: nm+=1; continue
                    # scored blind among the untouched like slopes: the planted slope replaces its own untouched version
                    rw=[dict(code=j,h=(q if j==i else x)['h'],d=(q if j==i else x)['d']) for j,x in enumerate(b)]
                    J,no=judge(rw,kind)
                    if no<(MIN_LIKE if kind=='height' else MIN_LIKE_SHIFT)+1: nm+=1; continue
                    ns+=1; nh+=J[i]['state']=='seen and moving'
                    err.append((q['h']['low']-q['h']['up'])-(b[i]['h']['low']-b[i]['h']['up']) if kind=='height' else q['d']['down']-b[i]['d']['down'])
                e.update({key+'_n':ns,key+'_hit':nh,key+'_unmeas':nm,key+'_got':float(np.median(err)) if err else None})
            rows.append(e)
    D=pd.DataFrame(rows); D.to_csv(WORK+f'proof_{role}{TAG}.csv',index=False); pd.set_option('display.width',250); pd.set_option('display.max_columns',60)
    print(D.round(2).to_string())
    for (g,s),q in D.groupby(['ground','size']):
        print(g,s,'sites',len(q),{k:(int(q[k+'_hit'].sum()),int(q[k+'_n'].sum())) for k in('height1','height2','height5','shift3') if k+'_n' in q})
if sys.argv[-1]=='sum':
    o={}
    for f in sorted(glob.glob(WORK+f'proof_{role}_[0-9].json')): o.update(json.load(open(f)))
    summarise(o)
else: main()
print('DONE')
