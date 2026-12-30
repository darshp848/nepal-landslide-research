import numpy as np,glob,collections,json
from numpy.fft import rfft2,irfft2
out={}
for d in sorted(glob.glob('cache/win/*')):
    g=np.load(d+'/geom.npz'); G=collections.defaultdict(list)
    for f in sorted(glob.glob(d+'/2*_2*.npz')):
        z=np.load(f); k=tuple(float(x) for x in np.round((z['tr']-g['tr'])[[2,5]]/.001,1)); G[k].append(z['cc'][:360,:400].astype('f4'))
    if len(G)<2: continue
    ks=list(G); m={k:np.mean(G[k],0) for k in ks}
    def hp(a): 
        import cv2; return a-cv2.GaussianBlur(a,(0,0),4)
    a=hp(m[ks[0]]); 
    for k in ks[1:]:
        b=hp(m[k]); c=irfft2(rfft2(a)*np.conj(rfft2(b)),a.shape); i,j=np.unravel_index(c.argmax(),c.shape); i=i if i<180 else i-360; j=j if j<200 else j-400
        print(d.split('/')[-1],ks[0],k,'content of 2nd must move by (rows,cols)',i,j,'corr',round(float(c.max()/np.sqrt((a**2).sum()*(b**2).sum())),2),'at zero',round(float(c[0,0]/np.sqrt((a**2).sum()*(b**2).sum())),2))
    # against the frame's own layover/shadow geometry: U-based check of the group with zero offset is implicit
