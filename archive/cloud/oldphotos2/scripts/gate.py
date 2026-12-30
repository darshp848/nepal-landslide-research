"""Gate: (a) known shifts at Langtang, (b) Chamoli from Landsat 8 alone (Sentinel-2 beside it), (c) stable ground at Chamoli."""
from measure import *
from test_a import known_shift
out={}
F=load('langtang_2026'); poly,ter,names,cen,pts,dirs=slopes(F); icf=ice_fn(ter); P=np.vstack([p[ter_at(ter,'ice',p)==0] for n,p in zip(names,pts) if n.startswith('like')][::3]); rows=[]
for q in ('LT05','LE07','LC08','S2'):
    ks=[k for k in F['windows'] if k.endswith(q)]; al=sorted({i['date'] for k in ks for h in F['windows'][k] for i in h}); f=lambda d:f"{CACHE}/img/langtang_2026/{q}_{d}_{BAND[q]}"
    r=known_shift(f(al[0]),f(al[-1]),q,icf,P,'gate'); rows+=[dict(x,early=al[0],late=al[-1]) for x in r]; print(q,al[0],al[-1],[(x['shift_px'],x['axis'],round(x['recovered_px'],3),x['n'],x['passed']) for x in r],flush=True)
out['a']=rows; out['a_pass']=all(x['passed'] for x in rows)
r=run_window('chamoli_2021','CH',unmask_ice=True)
for tag,sel in (('LC08',r['sensor']=='LC08'),('S2',r['sensor']=='S2'),('both',None)):
    q=score(r,ref='steep',sel=sel)
    if q is None: out['b_'+tag]=None; continue
    ang=math.degrees(math.atan2(q['east'],q['north'])); off=abs((ang-22.5+180)%360-180)
    q.update(direction_deg=ang%360,off_from_NNE=off,total_speed=math.hypot(q['east'],q['north'])); lim=max(q['like_p95'],q['stable_absp95'])
    q['passed']=bool(2<=q['v']<=8 and off<=45 and q['v']>lim); q.pop('speeds'); out['b_'+tag]=q; print(tag,{k:(round(v,3) if isinstance(v,float) else v) for k,v in q.items()},flush=True)
out['b_pass']=bool(out['b_LC08'] and out['b_LC08']['passed']); out['gate_pass']=out['a_pass'] and out['b_pass']
print('GATE a',out['a_pass'],'b',out['b_pass']); json.dump(out,open(CACHE+'/gate.json','w'),indent=1)
