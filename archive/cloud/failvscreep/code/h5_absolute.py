"""Absolute position of a stack against GLO-30 terrain at quarter-pixel steps: the mean (aligned) coherence pattern regressed on slope, sensitivity, layover, shadow and aspect terms moved by (dy,dx).
Returned offset (dy,dx): image[r,c] really lies at grid position [r+dy,c+dx]."""
import numpy as np; from scipy.ndimage import map_coordinates; from h2_shift import hp
def absolute(mean_cc,terrain,step=.25,r=2.):
    y0=hp(np.nan_to_num(mean_cc),np.isfinite(mean_cc),7); H,W=y0.shape; s=np.arange(-r,r+1e-6,step); T=[hp(np.nan_to_num(t),np.isfinite(t),7) for t in terrain]; ok=np.all([np.isfinite(t) for t in T],0); T=[np.nan_to_num(t) for t in T]; R=np.full((len(s),len(s)),np.nan); rr,cc=np.mgrid[4:H-4,4:W-4].astype('f8'); y=y0[4:-4,4:-4]
    for i,dy in enumerate(s):
        for j,dx in enumerate(s):
            X=np.stack([map_coordinates(t,[rr+dy,cc+dx],order=1) for t in T],-1); q=np.isfinite(y)&ok[4:-4,4:-4]; A=np.c_[np.ones(q.sum()),X[q]]; G=A.T@A+1e-9*np.eye(A.shape[1]); b=np.linalg.solve(G,A.T@y[q]); e=y[q]-A@b; R[i,j]=1-(e@e)/((y[q]-y[q].mean())**2).sum()
    i,j=np.unravel_index(np.nanargmax(R),R.shape)
    def par(v,k): return 0. if k in(0,len(v)-1) else .5*(v[k-1]-v[k+1])/(v[k-1]-2*v[k]+v[k+1])
    return dict(dy=float(s[i]+step*par(R[:,j],i)),dx=float(s[j]+step*par(R[i],j)),r2=float(R[i,j]),r2_zero=float(R[len(s)//2,len(s)//2]))
