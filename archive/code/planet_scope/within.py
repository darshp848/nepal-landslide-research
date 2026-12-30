"""Test identical footprints across two dates of the same season, each end separately."""
import numpy as np
from pathlib import Path
d=Path('data/planet/regional')
orig=np.load(d/'earlier/grays.npz')
check=np.load(d/'verify/grays.npz')
z={}
for k in check.files:
 a,b=orig[k],check[k]
 assert a.shape==b.shape and np.array_equal(a[0],b[0])
 for name,i in [('base',1),('later',3)]:
  z[k+'_'+name]=np.concatenate((a[:1],a[i:i+2],b[i:i+2]))
np.savez(d/'verify/within.npz',**z)
print(len(z),'comparisons')
