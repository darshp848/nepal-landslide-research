"""Offsets of every coherence and unwrapped-phase window in a stack, measured from content (array-index space), and their correction.
coherence: each image against the stack's mean pattern, shifts -2..2 (sharp: median margin 0.25). phase: fine detail of each image against the signed sum of up to 24 other pairs sharing one of its two
acquisitions. Where one image is too noisy to decide, the shift found for its label class (phase label, coherence label, coherence shift) is used. Offsets are (dy,dx): image[r,c] belongs at [r+dy,c+dx].
absolute: the mean coherence pattern against terrain (slope, sensitivity, layover/shadow, glacier) from GLO-30 on the grid of the geometry files."""
import numpy as np,collections; from h2_shift import *
def move(a,s):
    dy,dx=s
    if dy==0 and dx==0: return a
    o=np.zeros_like(a); H,W=a.shape; o[max(dy,0):H+min(dy,0),max(dx,0):W+min(dx,0)]=a[max(-dy,0):H+min(-dy,0),max(-dx,0):W+min(-dx,0)]; return o
def H5(u): m=(u!=0)&np.isfinite(u)&(abs(u)<150); return np.nan_to_num(np.clip(hp(np.where(m,u,0),m,5),-3,3)).astype('f4')
def sh0(a,b):
    H,W=b.shape; x=b[2:H-2,2:W-2]; o=[]
    for dy,dx in SH:
        y=a[2-dy:H-2-dy,2-dx:W-2-dx]; q=(x!=0)&(y!=0); o.append(float((x*y)[q].sum()/np.sqrt((x[q]**2).sum()*(y[q]**2).sum()+1e-9)) if q.sum()>2000 else 0.)
    return np.array(o)
def align(getu,getc,P,labu,labc,terrain=None,seed=0,log=print):
    n=len(P); rng=np.random.default_rng(seed); r,rh=test_stack_c(getc,n,labc); cs=[None]*n; mg=np.zeros(n)
    for i,b in enumerate(r):
        if b: cs[i]=b[0]; mg[i]=b[2]
    # coherence: trust single images with a clear margin; the rest take the vote of their label class
    vote=collections.defaultdict(collections.Counter); [vote[(labu[i],labc[i])].update([cs[i]]) for i in range(n) if cs[i] and mg[i]>.03]
    c_=[cs[i] if cs[i] and mg[i]>.03 else (vote[(labu[i],labc[i])].most_common(1)[0][0] if vote[(labu[i],labc[i])] else (0,0)) for i in range(n)]
    HH=np.zeros((n,)+rh.shape,'f2'); 
    for i in range(n): HH[i]=H5(getu(i))
    ix=collections.defaultdict(list); [ix[e].append(i) for i,p in enumerate(P) for e in p.split('_')]
    us=list(c_); cls=[(labu[i],labc[i],c_[i]) for i in range(n)]; stat=None
    for it in range(3):   # first guess: phase sits where its coherence sits; then refined from content
        one=[None]*n; um=np.zeros(n); cur=collections.defaultdict(lambda:[np.zeros(25),0])
        for i in range(n):
            q=[(e,x) for e in P[i].split('_') for x in ix[e] if x!=i]
            if not q: continue
            q=[q[k] for k in rng.choice(len(q),min(24,len(q)),replace=False)]; s=np.zeros(rh.shape,'f4')
            for e,x in q: s+=(1 if (P[i][:8]==e)==(P[x][:8]==e) else -1)*move(HH[x],us[x]).astype('f4')
            o=sh0(HH[i].astype('f4'),s); one[i]=SH[int(o.argmax())]; um[i]=o.max()-np.sort(o)[-2]; a=cur[cls[i]]; a[0]+=o;a[1]+=1
        cb={k:(SH[int(v[0].argmax())],float((np.sort(v[0])[-1]-np.sort(v[0])[-2])/v[1]),v[1]) for k,v in cur.items()}
        new=[one[i] if one[i] and um[i]>.01 and max(map(abs,one[i]))<=1 else (cb[cls[i]][0] if cls[i] in cb and cb[cls[i]][1]>.002 and max(map(abs,cb[cls[i]][0]))<=1 else c_[i]) for i in range(n)]
        m=collections.Counter(new).most_common(1)[0][0]; ch=sum(a!=b for a,b in zip(new,us)); us=new; stat=cb
        if ch==0: break
    out=dict(cc=c_,unw=us,cc_margin=mg.tolist(),unw_margin=um.tolist(),classes=[[list(k[:2]),k[2],v[2],v[0],round(v[1],4)] for k,v in stat.items()],abs=None)
    if terrain is not None:
        T=[hp(np.nan_to_num(t),np.isfinite(t),7) for t in terrain]; H,W=rh.shape; o=[]
        for dy,dx in SH:
            y=rh[2-dy:H-2-dy,2-dx:W-2-dx]; X=np.stack([t[2:H-2,2:W-2] for t in T],-1); q=np.isfinite(y)&np.isfinite(X).all(-1); A=np.c_[np.ones(q.sum()),X[q]]; b=np.linalg.lstsq(A,y[q],rcond=None)[0]; o.append(1-((y[q]-A@b)**2).sum()/((y[q]-y[q].mean())**2).sum())
        o=np.array(o); out['abs']=dict(best=SH[int(o.argmax())],r2=float(o.max()),r2_zero=float(o[12]),r2_next=float(np.sort(o)[-2]))
    return out
def test_stack_c(getc,n,groups,nref=150,seed=0):
    rng=np.random.default_rng(seed); g=np.array(groups); u_,k_=np.unique(g,return_counts=True); big=np.flatnonzero(g==u_[k_.argmax()]); pick=np.sort(rng.choice(big,min(nref,len(big)),replace=False)); s=0;w=0;k=0
    for i in pick:
        c=getc(i).astype('f4'); m=c>0
        if m.mean()<.02: continue
        s=s+c;w=w+m;k+=1
    ref=np.where(w>=.3*k,s/np.maximum(w,1),np.nan); rh=hp(np.nan_to_num(ref),np.isfinite(ref),7); return [best(shifts(hp(c,c>0,7),rh)) if (c>0).mean()>.02 else None for c in (getc(i).astype('f4') for i in range(n))],rh
