"""Sensitivity: frozen rule with planted patches re-unwrapped. usage: sens_unwrap.py WORK REGIONS SEEDS OUT"""
import os,sys,pickle; W=sys.argv[1]; os.environ['FEAT']=W+'/feat'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import evalu as ev,mlcore as m,pandas as pd
o=[]
for n in sys.argv[2].split(','):
    R=m.Region(f'{W}/lic/{n}'); m.rule_prepare(R); g=ev.geo(n); s0=m.rule_score(R,-1); th=m.thr_for(s0,g['ok'],g['km2'],1.)
    for s in map(int,sys.argv[3].split(',')):
        P=m.plants(R,s,n=40); q=m.rule_score(R,-1,P,seed=s,reunwrap=True); h,_=m.hits(q,g['ok'],th,ev.feet(P)); f,_=m.hits(q,g['ok'],1.,ev.feet(P)); o+=[dict(region=n,seed=s,ff=1.,y=p['y'],x=p['x'],rate=p['rate'],hit=int(a),frozen=int(b)) for p,a,b in zip(P,h,f)]
    print(n,pd.DataFrame(o).query('region==@n')[['hit','frozen']].mean().round(3).to_dict(),flush=True)
pd.DataFrame(o).to_pickle(sys.argv[4])
