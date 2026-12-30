"""Optical texture screening only. No labels, coordinates or account access.
Register the later image by the reference ring, not the radar target.
"""
import numpy as np,csv
from scipy.ndimage import gaussian_filter,distance_transform_edt
out=[]
def corr(a,b):
    a=a-a.mean();b=b-b.mean()
    return float(a@b/np.sqrt((a@a)*(b@b))) if min(a.std(),b.std())>.5 else -1.
for key,arr in np.load('grays.npz').items():
    m,l,al,r,ar=arr
    yy,xx=np.where(m)
    d=distance_transform_edt(m==0)
    oy,ox=np.where((d>=5)&(d<=8))
    a,b=[gaussian_filter(g.astype(float),.7)-gaussian_filter(g.astype(float),2.2) for g in (l,r)]
    def score(y,x,i,j):return corr(a[y,x],b[y+i,x+j])
    ext,dy,dx=max((score(oy,ox,i,j),i,j) for i in range(-2,3) for j in range(-2,3))
    core=score(yy,xx,dy,dx)
    bright=max(float((l[yy,xx]>=245).mean()),float((r[yy+dy,xx+dx]>=245).mean()))
    valid=min((al[yy,xx]==255).mean(),(ar[yy+dy,xx+dx]==255).mean(),(al[oy,ox]==255).mean(),(ar[oy+dy,ox+dx]==255).mean())
    fail=[]
    if valid<.99:fail.append('coverage')
    if bright>.20:fail.append('bright')
    if max(abs(dx),abs(dy))==2:fail.append('edge')
    if ext<.60:fail.append('ring')
    if core<=-1 or min(a[yy,xx].std(),b[yy+dy,xx+dx].std())<2:fail.append('texture')
    out.append(dict(patch=key,dx=dx,dy=dy,ring=ext,inside=core,loss=ext-core,bright=bright,valid=valid,result=' '.join(fail) or 'OK'))
print(len(out),sum(r['result']=='OK' for r in out))
with open('scores.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
