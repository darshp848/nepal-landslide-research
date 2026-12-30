import sys,os,json,collections,time; sys.path.insert(0,'./work/fvc/code'); from h4_align import *; from concurrent.futures import ThreadPoolExecutor
CA='/root/claude-science-work/claude-042486f3/.cache/'; O=json.load(open('./work/fvc/work/origins_nepal.json')); g=np.load(CA+'geom.npz')
def lab(f,p,k): v=O.get(f'{f}|{p}|{k}'); return '?' if not isinstance(v,list) else f'{v[2]:.4f}{"a" if v[5]==1 else "p"}'+('*' if abs(v[4]-.001)>1e-7 else '')
for f in sys.argv[1:]:
    t=time.time(); P=sorted(p[:-4] for p in os.listdir(CA+'ifg/'+f) if 'tmp' not in p); bt=lambda p:(__import__('datetime').datetime.strptime(p[9:],'%Y%m%d')-__import__('datetime').datetime.strptime(p[:8],'%Y%m%d')).days; P=[p for p in P if bt(p)<=96 or 300<=bt(p)<=430]; U=np.zeros((len(P),360,410),'f4'); Cc=np.zeros((len(P),360,410),'u1')
    def one(i): q=np.load(CA+'ifg/'+f+'/'+P[i]+'.npz'); U[i]=q['unw']; Cc[i]=q['cc']
    with ThreadPoolExecutor(2) as ex: list(ex.map(one,range(len(P))))
    T=[g['slope'],g[f+'_sens'],g[f+'_lay'],g[f+'_sha'],g['E'],g['N']]; r=align(lambda i:U[i],lambda i:Cc[i],P,[lab(f,p,'unw') for p in P],[lab(f,p,'cc') for p in P],T)
    json.dump(dict(P=P,**r),open('./work/fvc/work/align_'+f+'.json','w'),default=list); print(f,len(P),'pairs',round(time.time()-t),'s | cc shifts',collections.Counter(map(tuple,r['cc'])).most_common(5),'| unw shifts',collections.Counter(map(tuple,r['unw'])).most_common(5),'| unw differs from cc',sum(tuple(a)!=tuple(b) for a,b in zip(r['cc'],r['unw'])),'| absolute',r['abs'])
    [print('    ',c) for c in sorted(r['classes'],key=lambda c:-c[2])]
