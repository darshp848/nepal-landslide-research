"""Build and cache features, simple scores and plant tables. usage: make_feats.py LICDIR OUT REGIONS mode(dev|test)"""
import sys,os,time,pickle,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mlcore as m
lic,out,regs,mode=sys.argv[1:5]; os.makedirs(out,exist_ok=True)
TRAIN=range(0,5); TEST=range(100,104) if mode=='dev' else range(100,106)
def save(tag,F,S,extra,R):
    names=sorted(F); np.savez(f'{out}/{tag}.npz',X=np.stack([F[k] for k in names]).astype('f4'),names=names,**{'S_'+k:v for k,v in S.items()}); pickle.dump(extra,open(f'{out}/{tag}.pkl','wb'))
for n in regs.split(','):
    t=time.time(); R=m.Region(f'{lic}/{n}'); m.rule_prepare(R)
    pickle.dump(dict(ok=R.ok,km2=R.km2,tree=R.tree,slope=R.slope,sens=R.sens,bad=R.layover|R.shadow,h=R.h,bb=R.bb,px=R.px,py=R.py,pairs=R.pairs,coh=R.c[R.dt<=24.5/365.25].mean(0),loops=R._u0[2]),open(f'{out}/{n}_geo.pkl','wb'))
    def do(tag,sign,P,flip=None,rule=True,seed=0):
        if os.path.exists(f'{out}/{tag}.pkl'): return
        w=R.w*(sign if flip is None else flip[:,None,None]); c=R.c
        if P: w,c,_=m.add(R,w,c,None,P,seed)
        F=m.features(R,w,c); S=m.simple(R,F)
        if rule and flip is None: S['S4']=m.rule_score(R,sign,P,seed=seed)
        save(tag,F,S,[{k:p[k] for k in('Y','X','p','rate','area','kind','y','x')} for p in P],R)
    do(f'{n}_rev0',-1,[]); do(f'{n}_real',1,[])
    rng=np.random.default_rng(7); do(f'{n}_shuf',1,[],flip=rng.choice([-1.,1.],len(R.pairs)).astype('f4'),rule=False)
    if mode=='dev':
        for s in TRAIN:
            P=m.plants(R,s,n=40)+m.plants(R,s+500,n=12,sign=-1); fl=np.random.default_rng(s).choice([-1.,1.],len(R.pairs)).astype('f4') if s==4 else None     # last draw: random signs
            do(f'{n}_tr{s}',-1,P,flip=fl,rule=False,seed=s)
    for s in TEST: do(f'{n}_te{s}',-1,m.plants(R,s,n=40),seed=s)
    P=m.plants(R,900,n=45,sign=-1); do(f'{n}_uphill',-1,P,seed=900)
    print(n,'done',round(time.time()-t),'s km2',round(R.km2),'pairs',len(R.pairs),'loops',R._u0[2],flush=True)
