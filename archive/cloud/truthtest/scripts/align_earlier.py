"""Measure whole-pixel misalignment of every product from the data, correct it, write aligned copies. Steps:
1 coherence of each pair against the stack mean (iterated); 2 unwrapped against wrapped phase; 3 wrapped phase against coherence through local phase consistency;
4 stack mean against the DEM-predicted radar view."""
import json,glob,os,sys,collections,numpy as np,cv2
from numpy.fft import rfft2,irfft2
cv2.setNumThreads(1); os.makedirs('cache/win_al2',exist_ok=True); R=1; GAIN=.03   # moves of more than one pixel, or that gain less than this in correlation, are noise
def hp(a): return a-cv2.GaussianBlur(a.astype('f4'),(0,0),4)
def roll(a,s,fill=0):
    b=np.roll(a,s,(0,1)).copy(); i,j=s
    if i>0: b[:i]=fill
    if i<0: b[i:]=fill
    if j>0: b[:,:j]=fill
    if j<0: b[:,j:]=fill
    return b
def best(ref,a):
    """Whole-pixel move (rows, cols) that brings a onto ref, its correlation, the runner-up and the correlation without a move."""
    c=irfft2(rfft2(ref)*np.conj(rfft2(a)),ref.shape)/np.sqrt((ref**2).sum()*(a**2).sum()+1e-9); w=np.array([[c[i,j] for j in range(-R,R+1)] for i in range(-R,R+1)]); k=np.unravel_index(w.argmax(),w.shape); k=k if w.max()-w[R,R]>GAIN else (R,R); return (int(k[0]-R),int(k[1]-R)),float(w[k]),float(w[R,R])
def do(n):
    d=f'cache/win/{n}'; e=f'cache/win_al2/{n}'; g=np.load(d+'/geom.npz'); sh=g['U'].shape; Q=sorted(glob.glob(d+'/2*_2*.npz')); L=[]
    fit=lambda a,f: a if a.shape==sh else np.pad(a,((0,max(0,sh[0]-a.shape[0])),(0,max(0,sh[1]-a.shape[1]))),constant_values=f)[:sh[0],:sh[1]]
    for q in Q: z=np.load(q); L.append([fit(z['cc'],0),fit(z['ph'],0),fit(z['un'],-32768),q[-21:-4]])
    H=[hp(l[0]) for l in L]; key=[tuple(np.round((np.load(q)['tr']-g['tr'])[[2,5]]/.001,1)) for q in Q]; big=collections.Counter(key).most_common(1)[0][0]; gm={k:np.mean([h for h,x in zip(H,key) if x==k],0) for k in set(key)}
    gs={k:best(gm[big],gm[k])[0] for k in gm}; s=[gs[k] for k in key]        # first the shift between groups of pairs that carry the same grid label
    ref=np.mean([np.roll(h,k,(0,1)) for h,k in zip(H,s)],0)
    for it in range(3):                                                      # then single pairs, only where the gain is clear
        new=[]
        for h,k in zip(H,s):
            x=best(ref,h); c=lambda q: float((ref*np.roll(h,q,(0,1))).sum()/np.sqrt((ref**2).sum()*(h**2).sum()+1e-9)); ck=c(k)
            new.append((x[0] if x[1]-ck>.05 else k,max(ck,x[1]) if x[1]-ck>.05 else ck,c((0,0))))
        s=[x[0] for x in new]; ref=np.mean([np.roll(h,k,(0,1)) for h,k in zip(H,s)],0)
    m=collections.Counter(s).most_common(1)[0][0]
    # stack reference against terrain: cosine of the angle between ground normal and the view from the DEM
    dem=np.where(np.isfinite(g['dem']),g['dem'],np.nanmedian(g['dem'])); h=dem.reshape(sh[0],4,sh[1],4).mean((1,3)); py=111.2; px=111.32*np.cos(np.radians(g['tr'][5])); gy,gx=np.gradient(h,py,px); gy=-gy
    E,N,U=[np.where(np.isfinite(g[k]),g[k],0) for k in 'ENU']; ci=(-gx*E-gy*N+U)/np.sqrt(1+gx**2+gy**2); hU=best(hp(h),hp(np.nan_to_num(g['hgt'])))
    H2=[(E*0+np.median(E[U>0])),(N*0+np.median(N[U>0])),(U*0+np.median(U[U>0]))]; ci=(-gx*H2[0]-gy*H2[1]+H2[2])/np.sqrt(1+gx**2+gy**2)
    abs_=best(hp(np.clip(ci,-.2,.75)),ref); base=abs_[0] if abs_[1]>.12 else (0,0)
    os.makedirs(e,exist_ok=True); rec=[]
    for l,k,x in zip(L,s,new):
        cc,ph,un,p=l; z=np.exp(1j*ph.astype('f4')/1e4)*(cc>0); u=np.where(un==-32768,0,un/300.); v=(un!=-32768)
        c={}                                                      # unwrapped -> wrapped
        for i in (0,-1,1):
            for j in (0,-1,1): uu=np.roll(u,(i,j),(0,1)); vv=np.roll(v,(i,j),(0,1)); c[i,j]=abs((np.exp(-1j*uu)*z*vv).sum())/max(vv.sum(),1)
        a=max(c,key=c.get); a=a if c[a]-c[0,0]>GAIN else (0,0); q=abs(cv2.blur(z.real.astype('f4'),(3,3))+1j*cv2.blur(z.imag.astype('f4'),(3,3))); b=best(hp(cc),hp(q.astype('f4')))
        pc=b[0]; kc=(k[0]+base[0],k[1]+base[1]); kp=(kc[0]+pc[0],kc[1]+pc[1]); ku=(kp[0]+a[0],kp[1]+a[1])
        rec.append(dict(pair=p,cc=kc,ph=kp,un=ku,corr=round(x[1],2),corr0=round(x[2],2),qcorr=round(b[1],2),q0=round(b[2],2),uw=round(c[a],2),uw0=round(c[0,0],2)))
        np.savez(f'{e}/{p}.npz',cc=roll(cc,kc),ph=roll(ph,kp),un=roll(un,ku,-32768),tr=g['tr'])
    for f in glob.glob(d+'/sel_*')+[d+'/geom.npz']:
        t=e+'/'+os.path.basename(f)
        if not os.path.exists(t): os.link(f,t)
    json.dump(rec,open(e+'/align.json','w')); C=lambda k: dict(collections.Counter(str(r[k]) for r in rec).most_common(5))
    print(n,'| hgt vs DEM',hU,'| stack vs terrain',abs_,'used',base,'\n   cc',C('cc'),'\n   ph',C('ph'),'\n   un',C('un'),'| median corr',np.median([r['corr'] for r in rec]),'q',np.median([r['qcorr'] for r in rec]),np.median([r['q0'] for r in rec]),'uw',np.median([r['uw'] for r in rec]),np.median([r['uw0'] for r in rec]),flush=True)
if __name__=='__main__':
    for n in (sys.argv[1:] or [x.split('/')[-1] for x in sorted(glob.glob('cache/win/*'))]):
        try: do(n)
        except Exception as ex: print('ERR',n,repr(ex)[:200],flush=True)
