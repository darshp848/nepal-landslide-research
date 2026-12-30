"""Compiled replacements for lib.trailmax and lib.dedupe; same results (tested in test_fast)"""
import sys; sys.path.insert(0,'./work/runup/code')
import ctypes, numpy as np, lib as L
_f=ctypes.CDLL('./work/runup/code/libfast.so'); P=ctypes.c_void_p; _f.trailmax.argtypes=[P,P,ctypes.c_long,ctypes.c_long,ctypes.c_long,P]; _f.trailmax.restype=None
def trailmax(t,v,D):
    t=np.ascontiguousarray(t,np.int64); v=np.ascontiguousarray(v,float); o=np.empty(len(t)); _f.trailmax(t.ctypes.data,v.ctypes.data,len(t),int(D),6*L.HR,o.ctypes.data); o[o<=-1e30]=-np.inf; return o
def dedupe(t,hold=24*L.HR):
    t=np.asarray(t); out=[]; i=0
    while i<len(t): out.append(t[i]); i=np.searchsorted(t,t[i]+hold,'left')
    return np.array(out,np.int64)
def install(): L.trailmax=trailmax; L.dedupe=dedupe
if __name__=='__main__':
    r=np.random.default_rng(0)
    for n in(5,3000,40000):
        t=np.sort(r.integers(0,60*24*L.HR,n)); v=r.integers(0,30,n).astype(float)
        assert all(np.array_equal(L.trailmax(t,v,D*24*L.HR),trailmax(t,v,D*24*L.HR)) for D in(3,7)); assert np.array_equal(L.dedupe(t),dedupe(t))
    print('identical')
