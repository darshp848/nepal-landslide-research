"""THE one locked run. usage: locked.py WORK MODELDIR OUT"""
import os,sys,pickle,json; W,MD,O=sys.argv[1:4]; os.environ['FEAT']=W+'/feat'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import evalu as ev,mlcore as m,pandas as pd,numpy as np,lightgbm as lgb
import final_model as fm
L=['ALPF','ANDE','TURK','CALI']; ALLR=L+['ALPF_A','TURK_A']; MV=pickle.load(open(W+'/movers_locked.pkl','rb')); B=lgb.Booster(model_file=MD+'/mlscan_trees.txt'); CF=json.load(open(MD+'/mlscan_config.json')); CA={n:ev.rows(n) for n in fm.DEV}; cols=CF['features']
Bn=ev.fit(fm.DEV,[c for c in cols if c not in m.TERR],CA,50.); Bt=ev.fit(fm.DEV,m.TERR,CA,50.)
tree=lambda b:(lambda A,nm,S,g:ev.pmap(b,A,nm,g['ok'])); S_=lambda k:(lambda A,nm,S,g:S[k])
ME={'trees':(tree(B),0),'S4 frozen rule, loosened':(S_('S4'),0),'S1z stack':(S_('S1z'),1),'S2 wrapped rate':(S_('S2'),0),'S1 stack rate':(S_('S1'),1),'S3 phase gradient':(S_('S3'),2),'trees, no terrain':(tree(Bn),0),'terrain alone':(tree(Bt),0)}
a=[];b=[];ex=[]
for k,(f,s) in ME.items():
    for n in ALLR:
        q=ev.evaluate(n,f,range(100,106),MV.get(n),(.5,1.,2.),s); q[0]['method']=k; q[1]['method']=k; a.append(q[0]); b.append(q[1]); g=ev.geo(n); r=dict(method=k,region=n,km2=g['km2'],thr=q[2][1.])
        for tag in('shuf','uphill'):
            if tag=='shuf' and k.startswith('S4'): continue
            A,nm,S,P=ev.ld(f'{n}_{tag}'); z=m.smooth_score(f(A,nm,S,g),s); h,c=m.hits(z,g['ok'],q[2][1.],ev.feet(P)) if P else (None,m.clusters(g['ok']&(z>=q[2][1.]))[1]); r[tag+'_per100']=c/g['km2']*100
            if P: r['uphill_flagged']=h.mean()
        if k=='trees':
            A,nm,S,_=ev.ld(f'{n}_rev0'); z=f(A,nm,S,g); r['false_at_dev_threshold']=m.clusters(g['ok']&(z>=CF['threshold_1per100']))[1]/g['km2']*100
        if k.startswith('S4'):
            A,nm,S,_=ev.ld(f'{n}_rev0'); r['frozen_false_per100']=m.clusters(g['ok']&(S['S4']>=1))[1]/g['km2']*100; hh=[]
            for s2 in range(100,106): _,_,S,P=ev.ld(f'{n}_te{s2}'); hh+=list(m.hits(S['S4'],g['ok'],1.,ev.feet(P))[0])
            r['frozen_recall']=np.mean(hh)
        ex.append(r)
    print(k,'done',flush=True)
a=pd.concat(a);b=pd.concat(b);ex=pd.DataFrame(ex); O2=[]
for n in L: O2+=fm.objects(n,lambda A,nm,g:ev.pmap(B,A,nm,g['ok']),CF['threshold_2per100'],range(100,106))
O2=pd.DataFrame(O2,columns=['region','pmax','lpx','true']); p=np.clip(O2.pmax,1e-4,1-1e-4); c=CF['conf']; O2['conf']=1/(1+np.exp(-(c['coef'][0]*np.log(p/(1-p))+c['coef'][1]*O2.lpx+c['b'])))
pickle.dump((a,b,ex,O2),open(O,'wb')); print('DONE')
