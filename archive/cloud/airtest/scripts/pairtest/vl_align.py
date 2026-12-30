"""Put the extra pairs on the grid of the earlier ones: hp/best and the limits of align_earlier.py. Reference = mean aligned coherence texture of the earlier pairs. Group (file label) first, single pairs only where clearly better."""
import os,sys,json,collections; sys.path.insert(0,'./work/fc/code'); os.chdir('/tmp'); os.makedirs('/tmp/cache/win_al2',exist_ok=True)
import numpy as np,cv2; from align_earlier import hp,best,GAIN; import fc_core as F; from numpy.fft import rfft2,irfft2
W=json.load(open(F.P+'pt/vl/want.json'))
for f in sys.argv[1:]:
    A=json.load(open(f'{F.P}ifg/{f}/align.json')); Q=[p for p in W[f] if os.path.exists(f'{F.P}ifg/{f}/{p}.npz')]; y,x=json.load(open(f'{F.P}ifg/{f}/align_summary.json'))['crop']; s=(slice(y,y+448),slice(x,x+768))
    ref=np.mean([np.roll(hp(np.load(f'{F.P}ifg/{f}/{p}.npz')['c'][s]).astype('f4'),A[p][0],(0,1)) for p in sorted(A)[::3]],0)
    lab={l.split(',')[1]:tuple(l.strip().split(',')[4:6]) for l in open(F.P+'download_log.csv') if l.startswith(f+',') and ',ok,' in l}; H=[];Z=[]
    for p in Q:
        z=np.load(f'{F.P}ifg/{f}/{p}.npz'); cc=z['c'][s]; H.append(hp(cc).astype('f4')); q=np.exp(1j*z['w'][s].astype('f4')/9000)*(cc>0); Z.append(hp(abs(cv2.blur(q.real.astype('f4'),(3,3))+1j*cv2.blur(q.imag.astype('f4'),(3,3))).astype('f4')).astype('f4'))
    key=[lab.get(p,('?','?')) for p in Q]; K0=[k[0] for k in key]
    def bst(r,a):      # best of the 5 x 5 whole-pixel shifts (earlier frames sit up to one pixel from their neighbours' label group)
        g={(i,j):float((r*np.roll(a,(i,j),(0,1))).sum()/np.sqrt((r**2).sum()*(a**2).sum()+1e-9)) for i in range(-2,3) for j in range(-2,3)}; k=max(g,key=g.get); return k,g[k],g
    gs={k:bst(ref,np.mean([a for a,b in zip(H,K0) if b==k],0)) for k in set(K0)}; sh=[]
    for a,k in zip(H,K0): b=bst(ref,a); sh.append(b[0] if b[1]-b[2][gs[k][0]]>.05 else gs[k][0])
    pg={}
    for k in set(key):
        ix=[i for i,q in enumerate(key) if q==k]; tot=np.zeros((3,3))
        for i in ix: c=irfft2(rfft2(H[i])*np.conj(rfft2(Z[i])),H[i].shape)/np.sqrt((H[i]**2).sum()*(Z[i]**2).sum()+1e-9); tot+=np.array([[c[a,b] for b in (-1,0,1)] for a in (-1,0,1)])
        tot/=len(ix); a=np.unravel_index(tot.argmax(),(3,3)); pg[k]=(int(a[0]-1),int(a[1]-1)) if tot.max()-tot[1,1]>GAIN else (0,0)
    out={}
    for i,p in enumerate(Q): b=best(H[i],Z[i]); r=b[0] if (b[1]-b[2]>GAIN and b[1]>.1) else pg[key[i]]; out[p]=[[int(v) for v in sh[i]],[int(sh[i][0]+r[0]),int(sh[i][1]+r[1])]]
    json.dump(out,open(f'{F.P}pt/vl/align_{f}.json','w')); C=lambda i:dict(collections.Counter(str(v[i]) for v in out.values()))
    old=collections.defaultdict(collections.Counter); [old[lab[p][0]].update([str(A[p][0])]) for p in A if p in lab]
    print(json.dumps(dict(frame=f,pairs=len(Q),groups={k:[list(v[0]),round(v[1],2),K0.count(k)] for k,v in gs.items()},earlier_groups={k:dict(v) for k,v in old.items()},coherence=C(0),phase=C(1))),flush=True)
