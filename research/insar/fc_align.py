"""Whole-pixel alignment per frame, the method of fastmovers/align.py (its hp/best functions and limits), on a textured crop of the big window.
Writes ifg/<frame>/align.json: pair -> [[rows,cols] for coherence, [rows,cols] for phase], and a line of counts."""
import os,sys,json,collections,numpy as np,cv2
os.chdir('/tmp'); os.makedirs('/tmp/cache/win_al2',exist_ok=True); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from align_earlier import hp,best,GAIN
import fc_core as F
from numpy.fft import rfft2,irfft2
def do(f):
    g=F.geom(f); SEL=json.load(open(f'{F.P}ifg/{f}/sel.json')); Q=[p for q in ('1','2') for p in SEL[q] if os.path.exists(f'{F.P}ifg/{f}/{p}.npz')]
    U=g['U']!=0; best_=None; h,w=min(448,F.HH),768
    for y in range(0,F.HH-h+1,38):
        for x in range(0,F.WW-w+1,64):
            v=U[y:y+h,x:x+w].mean()
            if best_ is None or v>best_[0]+.001: best_=(v,y,x)
    _,y,x=best_; s=(slice(y,y+h),slice(x,x+w)); H=[];Z=[]
    lab={l.split(',')[1]:tuple(l.strip().split(',')[4:6]) for l in open(F.P+'download_log.csv') if l.startswith(f+',') and ',ok,' in l}
    for p in Q:
        z=np.load(f'{F.P}ifg/{f}/{p}.npz'); cc=z['c'][s]; H.append(hp(cc).astype('f4')); q=np.exp(1j*z['w'][s].astype('f4')/9000)*(cc>0); Z.append(hp(abs(cv2.blur(q.real.astype('f4'),(3,3))+1j*cv2.blur(q.imag.astype('f4'),(3,3))).astype('f4')).astype('f4'))
    key=[lab.get(p,('?','?')) for p in Q]; big=collections.Counter(k[0] for k in key).most_common(1)[0][0]; K0=[k[0] for k in key]
    gm={k:np.mean([a for a,b in zip(H,K0) if b==k],0) for k in set(K0)}; gs={k:best(gm[big],gm[k])[0] for k in gm}; sh=[gs[k] for k in K0]; ref=np.mean([np.roll(a,k,(0,1)) for a,k in zip(H,sh)],0)
    for it in range(3):
        new=[]
        for a,k in zip(H,sh):
            r=best(ref,a); c=lambda q: float((ref*np.roll(a,q,(0,1))).sum()/np.sqrt((ref**2).sum()*(a**2).sum()+1e-9)); ck=c(k); new.append(r[0] if r[1]-ck>.05 else k)
        sh=new; ref=np.mean([np.roll(a,k,(0,1)) for a,k in zip(H,sh)],0)
    dem=g['hgt'][s]; py=111.2; px=111.32*np.cos(np.radians(28.3)); gy,gx=np.gradient(dem,py,px); gy=-gy; ok=g['U'][s]>0; M=[float(np.median(g[k][s][ok])) for k in 'ENU']
    ci=(-gx*M[0]-gy*M[1]+M[2])/np.sqrt(1+gx**2+gy**2); ab=best(hp(np.clip(ci,-.2,.75).astype('f4')),ref); base=ab[0] if ab[1]>.12 else (0,0)
    pg={}                                                   # phase against coherence: first per pair of labels, then per pair where clear
    for k in set(key):
        ix=[i for i,q in enumerate(key) if q==k]; tot=np.zeros((3,3))
        for i in ix:
            c=irfft2(rfft2(H[i])*np.conj(rfft2(Z[i])),H[i].shape)/np.sqrt((H[i]**2).sum()*(Z[i]**2).sum()+1e-9); tot+=np.array([[c[a,b] for b in (-1,0,1)] for a in (-1,0,1)])
        tot/=len(ix); a=np.unravel_index(tot.argmax(),(3,3)); pg[k]=(int(a[0]-1),int(a[1]-1)) if tot.max()-tot[1,1]>GAIN else (0,0)
    out={}; np_=[]
    for i,p in enumerate(Q):
        b=best(H[i],Z[i]); r=b[0] if (b[1]-b[2]>GAIN and b[1]>.1) else pg[key[i]]; kc=(sh[i][0]+base[0],sh[i][1]+base[1]); kp=(kc[0]+r[0],kc[1]+r[1]); out[p]=[[int(v) for v in kc],[int(v) for v in kp]]
    json.dump(out,open(f'{F.P}ifg/{f}/align.json','w')); C=lambda i: dict(collections.Counter(str(v[i]) for v in out.values()))
    r=dict(frame=f,pairs=len(Q),crop=(y,x),stack_vs_terrain=[list(ab[0]),round(ab[1],3),round(ab[2],3)],base=list(base),label_groups={k:[list(gs[k]),K0.count(k)] for k in gm},phase_by_label={str(k):list(v) for k,v in pg.items()},coherence=C(0),phase=C(1),moved=sum(v!=[[0,0],[0,0]] for v in out.values()))
    json.dump(r,open(f'{F.P}ifg/{f}/align_summary.json','w')); print(json.dumps(r),flush=True)
if __name__=='__main__':
    for f in sys.argv[1:]: do(f)
