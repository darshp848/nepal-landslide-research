"""Reference sensitivity on measured shifts only. Post-hoc diagnostic, not a significance test."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import csv
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from pathlib import Path
D=Path('data/planet')
allrows=list(csv.DictReader(open(D/'windows.csv')))
def plane(x,y):
    a=np.column_stack([np.ones(len(x)),x])
    return np.stack([least_squares(lambda b:a@b-z,np.zeros(3),loss='soft_l1',f_scale=.5).x for z in y.T],axis=1)
def compare(b,t):
    x,y=b[:,:2],b[:,2:]
    q,tgt=t[:,:2],t[:,2:]
    near=np.argsort(np.linalg.norm(x-q.mean(0),axis=1))[:12]
    pred=np.column_stack([np.ones(len(q)),q])@plane(x,y)
    return np.array([np.median(tgt,axis=0)-np.median(y,axis=0),
                     np.median(tgt,axis=0)-np.median(y[near],axis=0),
                     np.median(tgt-pred,axis=0)])
out=[]
for s,e in [('20260812','20260825'),('20240815','20240831')]:
    def group(name):
        a=np.array([[float(r[k]) for k in ('x','y','east','north')] for r in allrows if r['start']==s and r['end']==e and r['kind']==name and float(r['ncc'])>=.70])
        a[:,:2]=(a[:,:2]-np.array([355630,3129901]))/1000
        return a
    b=group('control');t=group('target')
    res=compare(b,t)
    groups=sorted(set(tuple(sorted(k)) for k in cKDTree(b[:,:2]).query(b[:,:2],k=len(t))[1]))
    refs=np.array([compare(np.delete(b,g,axis=0),b[list(g)]) for g in groups])
    for j,label in enumerate(['all','nearest12','plane']):
        x,y=res[j]
        at_least=(refs[:,j,0]<=x).sum()
        out.append(dict(start=s,end=e,method=label,east=round(x,3),north=round(y,3),background_as_far_west=at_least,background_groups=len(groups),p95_abs_east=round(np.percentile(abs(refs[:,j,0]),95),3)))
        print(*out[-1].values())
with open(D/'references.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
