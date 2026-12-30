import sys,os,json,pickle; sys.path.insert(0,'./work/fvc/code'); from h4_align import *; from h5_absolute import *
CA='/root/claude-science-work/claude-042486f3/.cache/'; g=np.load(CA+'geom.npz'); O=json.load(open('work/origins_nepal.json')); T0=g['tr']; meta=pickle.load(open(CA+'meta.pkl','rb')); rng=np.random.default_rng(0)
for f in ('121D_06267_131313','019D_06217_131313','085A_06253_131313'):
    A=json.load(open(f'work/align_{f}.json')); cs=[tuple(x) for x in A['cc']]; v=O[f'{f}|META|E']; half=.0005 if v[5]==2 else 0; fx=(T0[2]-(v[2]-half))/v[4]; fy=((v[3]+half)-T0[5])/v[4]; w=meta[f]['win']
    print(f,'window start',w,'exact',round(fx,2),round(fy,2),'expected residual (dy,dx)',round(w[1]-fy,2),round(w[0]-fx,2))
    T=[g['slope'],g[f+'_sens'],g[f+'_lay'],g[f+'_sha'],g['E'],g['N']]
    for s in sorted(set(cs)):
        q=[p for p,x in zip(A['P'],cs) if x==s]; q=[q[i] for i in rng.choice(len(q),min(200,len(q)),replace=False)]; a=0;b=0
        for p in q: c=np.load(f'{CA}ifg/{f}/{p}.npz')['cc'].astype('f4'); a=a+c;b=b+(c>0)
        m=np.where(b>.3*len(q),a/np.maximum(b,1),np.nan); print('   content group',s,len(q),{k:round(x,3) for k,x in absolute(m,T).items()})
