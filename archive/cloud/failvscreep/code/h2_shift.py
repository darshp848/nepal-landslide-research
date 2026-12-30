"""Content test for one-pixel offsets, in array-index space. For every pair: the coherence image is correlated with the stack's reference coherence pattern at shifts of -2..2 pixels; the unwrapped
phase is tested through its own pixel-to-pixel roughness, which is large where coherence is low. The best shift is the offset of that image relative to the reference. No rate is computed."""
import numpy as np
from scipy.ndimage import uniform_filter
SH=[(a,b) for a in range(-2,3) for b in range(-2,3)]
def hp(a,m,k=5):   # high-pass with missing pixels
    w=uniform_filter(m.astype('f4'),k); s=uniform_filter(np.where(m,a,0).astype('f4'),k); return np.where(m&(w>.5),a-s/np.maximum(w,1e-6),np.nan)
def corr(x,y):
    q=np.isfinite(x)&np.isfinite(y)
    if q.sum()<2000: return np.nan
    a=x[q]-x[q].mean(); b=y[q]-y[q].mean(); return float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()+1e-12))
def shifts(img,ref):
    """correlation of ref with img moved by (dy,dx); best (dy,dx) means img[r,c] belongs at [r+dy,c+dx]"""
    H,W=ref.shape; o=[]
    for dy,dx in SH: o.append(corr(img[2-dy:H-2-dy,2-dx:W-2-dx],ref[2:H-2,2:W-2]))
    return np.array(o)
def rough(u):      # log of local scatter of wrapped neighbour differences: insensitive to unwrapping jumps
    m=(u!=0)&np.isfinite(u)&(abs(u)<1e4); u=np.where(m,u,0); wr=lambda d:np.angle(np.exp(1j*d)); s=np.zeros(u.shape,'f4'); n=s.copy()
    for ax in(0,1):
        d=np.diff(u,axis=ax); q=(m[1:]&m[:-1]) if ax==0 else (m[:,1:]&m[:,:-1]); v=np.where(q,wr(d)**2,0)
        if ax==0: s[1:]+=v;s[:-1]+=v;n[1:]+=q;n[:-1]+=q
        else: s[:,1:]+=v;s[:,:-1]+=v;n[:,1:]+=q;n[:,:-1]+=q
    return np.where(n>=2,np.log(s/np.maximum(n,1)+1e-3),np.nan)
def best(o):
    if not np.isfinite(o).any(): return None
    i=int(np.nanargmax(o)); z=np.nanmax(np.delete(o,i)); return SH[i],float(o[i]),float(o[i]-z),float(o[12])
def test_stack(getu,getc,n,groups,nref=150,seed=0):
    """groups: label class per pair; the reference pattern comes from the biggest coherence class"""
    rng=np.random.default_rng(seed); g=np.array(groups); u_,c_=np.unique(g,return_counts=True); big=np.flatnonzero(g==u_[c_.argmax()]); pick=np.sort(rng.choice(big,min(nref,len(big)),replace=False)); s=None;k=0
    for i in pick:
        c=getc(i).astype('f4'); m=c>0
        if m.mean()<.05: continue
        a=np.where(m,c,np.nan); s=(np.nan_to_num(a),m.astype('f4')) if s is None else (s[0]+np.nan_to_num(a),s[1]+m); k+=1
    ref=np.where(s[1]>=.3*k,s[0]/np.maximum(s[1],1),np.nan); rh=hp(np.nan_to_num(ref),np.isfinite(ref),7); out=[]
    for i in range(n):
        c=getc(i).astype('f4'); u=getu(i); out.append((best(shifts(hp(c,c>0,7),rh)),best(-shifts(rough(u),rh)*1.0)))
    return out,rh
