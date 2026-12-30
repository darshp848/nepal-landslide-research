"""truthtest part B: alignment, local reference, quiet patches, and the unchanged pairtest speeds and verdict per slope. usage: tt_test.py WINDOW_ID -> tt/res_<id>.pkl"""
import sys,glob,collections,pickle; from tt_lib import *; import fc_core as F, cv2
from align_earlier import hp,best,GAIN
from numpy.fft import rfft2,irfft2
def align(H,Z,key,dem_view,ok):
    """fc_align.do, same steps and limits, on this window"""
    big=collections.Counter(k[0] for k in key).most_common(1)[0][0]; K0=[k[0] for k in key]; gm={k:np.mean([a for a,b in zip(H,K0) if b==k],0) for k in set(K0)}; gs={k:best(gm[big],gm[k])[0] for k in gm}; sh=[gs[k] for k in K0]; ref=np.mean([np.roll(a,k,(0,1)) for a,k in zip(H,sh)],0)
    for it in range(3):
        new=[]
        for a,k in zip(H,sh): r=best(ref,a); c=lambda q: float((ref*np.roll(a,q,(0,1))).sum()/np.sqrt((ref**2).sum()*(a**2).sum()+1e-9)); new.append(r[0] if r[1]-c(k)>.05 else k)
        sh=new; ref=np.mean([np.roll(a,k,(0,1)) for a,k in zip(H,sh)],0)
    ab=best(hp(np.clip(dem_view,-.2,.75).astype('f4')),ref); base=ab[0] if ab[1]>.12 else (0,0); pg={}
    for k in set(key):
        ix=[i for i,q in enumerate(key) if q==k]; tot=np.zeros((3,3))
        for i in ix: c=irfft2(rfft2(H[i])*np.conj(rfft2(Z[i])),H[i].shape)/np.sqrt((H[i]**2).sum()*(Z[i]**2).sum()+1e-9); tot+=np.array([[c[a,b] for b in (-1,0,1)] for a in (-1,0,1)])
        tot/=len(ix); a=np.unravel_index(tot.argmax(),(3,3)); pg[k]=(int(a[0]-1),int(a[1]-1)) if tot.max()-tot[1,1]>GAIN else (0,0)
    out=[]
    for i in range(len(H)): b=best(H[i],Z[i]); r=b[0] if (b[1]-b[2]>GAIN and b[1]>.1) else pg[key[i]]; kc=(sh[i][0]+base[0],sh[i][1]+base[1]); out.append((kc,(kc[0]+r[0],kc[1]+r[1])))
    return out,dict(terrain=[list(map(int,ab[0])),round(ab[1],2)],base=list(map(int,base)),moved_c=sum(a!=(0,0) for a,_ in out),moved_p=sum(b!=(0,0) for _,b in out),n=len(out))
def main(wid):
    w=[x for x in json.load(open(P+'tt/windows.json')) if x['id']==wid][0]; g=geo(w['frame'],*w['centre']); fs=sorted(glob.glob(f'{P}tt/ifg/{wid}/2*_2*.npz')); fs=[f for f in fs if '.tmp' not in f]; pairs=[os.path.basename(f)[:17] for f in fs]; c=[];ph=[];key=[]
    for f in fs: z=np.load(f); c.append(z['c']); ph.append(z['w']); key.append(tuple(z['lab']))
    H=[hp(a).astype('f4') for a in c]; Z=[]
    for a,b in zip(ph,c): q=np.exp(1j*a.astype('f4')/9000)*(b>0); Z.append(hp(abs(cv2.blur(q.real.astype('f4'),(3,3))+1j*cv2.blur(q.imag.astype('f4'),(3,3))).astype('f4')).astype('f4'))
    gy,gx=np.gradient(g['hgt'],g['py'],g['px']); gy=-gy; ok=g['U']>0; Me=[float(np.median(g[k][ok])) for k in 'ENU']; A,info=align(H,Z,key,(-gx*Me[0]-gy*Me[1]+Me[2])/np.sqrt(1+gx**2+gy**2),ok); del H,Z
    K=len(fs); R=type('R',(),{})(); w_=np.stack([np.roll(a,s[1],(0,1)) for a,s in zip(ph,A)]).astype('f4')/9000; cc=np.stack([np.roll(a,s[0],(0,1)) for a,s in zip(c,A)]).astype('f4')/255; va=(w_!=0)&g['cov']; cc[~va]=0; w_[~va]=0
    R.has=g['cov']&(va.mean(0)>.2); R.ice=g['ice']>.3; R.ok=R.has&~R.ice&(g['slope']>=10); R.hp=g['hp']; R.sg=g['sg']; dt=np.array([F.fm.days(p) for p in pairs]); coh=cc[dt<=24].mean(0); px=g['pix']&R.has; ab=abs(g['sens']); Fa=[];Wt=[]
    for i in range(0,K,40): fa,wt,*_=F.reference(R,w_[i:i+40],cc[i:i+40]); Fa.append(fa); Wt.append(wt)
    Fa=np.concatenate(Fa); Wt=np.concatenate(Wt); res=[]; ny,nx=ab.shape; inn=np.zeros((ny,nx),bool); inn[HH-72:HH+72,HW-105:HW+105]=True; lst=np.zeros((ny,nx),bool)
    for s in w['slopes']: q=np.array(s['cells']); lst[q[:,0],q[:,1]]=True
    lst=cv2.dilate(lst.astype('u1'),np.ones((5,5)))>0; Y,X=np.mgrid[:ny,:nx]; free=px&inn&~lst; fy,fx=np.nonzero(free); feat=lambda k:np.array([g['slope'][k].mean()/5,g['hgt'][k].mean()/200,np.cos(np.radians(g['aspect'][k])).mean()/.35,np.sin(np.radians(g['aspect'][k])).mean()/.35,coh[k].mean()/.08,ab[k].mean()/.15])
    pha=lambda k:((Wt[:,k]*np.exp(1j*Fa[:,k])).sum(1).astype('c8'),Wt[:,k].sum(1).astype('f4'),int(k.sum()),float(ab[k].mean()),float(coh[k].mean()))
    for s in w['slopes']:
        q=np.array(s['cells']); M=np.zeros((ny,nx),bool); M[q[:,0],q[:,1]]=True; M&=px; o=dict(name=s['name'],group=s['group'],n=int(M.sum()),quiet=[])
        if M.sum()>=4:
            o['ph']=pha(M); n=int(M.sum()); cy,cx=q.mean(0); f0=feat(M); ds=np.hypot((fy-cy)*g['py']*.001,(fx-cx)*g['px']*.001); I=np.flatnonzero((ds>=2)&(ds<=7)); I=I[np.random.default_rng(7).permutation(len(I))[:1500]]; cd=[]
            for i in I:
                a,b=fy[i],fx[i]; r=int(np.ceil(np.sqrt(n)))+2; y0,x0=max(0,a-r),max(0,b-r); sub=free[y0:a+r+1,x0:b+r+1]; yy,xx=np.nonzero(sub)
                if len(yy)<n: continue
                k=np.argsort((yy+y0-a)**2+(xx+x0-b)**2,kind='stable')[:n]; k=(yy[k]+y0,xx[k]+x0); cd.append((float(((feat(k)-f0)**2).sum()),k))
            cd.sort(key=lambda t:t[0]); used=np.zeros((ny,nx),bool)
            for d_,k in cd:
                if used[k].any(): continue
                T=np.zeros((ny,nx),bool); T[k]=True; o['quiet'].append(pha(T)+(d_,)); used|=T
                if len(o['quiet'])==2: break
        res.append(o)
    pickle.dump(dict(id=wid,frame=w['frame'],pairs=pairs,info=info,res=res),open(f'{P}tt/res_{wid}.pkl','wb')); print(wid,K,'pairs',info,[(o['name'],o['n'],len(o['quiet'])) for o in res],flush=True)
for x in sys.argv[1].split(','): main(x)
