"""All scripts run from this directory. PACKET points to the unpacked directory containing TASK.md."""
from pathlib import Path
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import numpy as np,pandas as pd, scipy.stats as st, json, csv, re
from scipy.optimize import brentq
root=Path(os.environ.get('PACKET','../packet'))/'studies'
O,H,L,F='oldphotos2','slopehistory','landform','farflow'
def read(s,name,**kw):
    return pd.read_csv(root/s/((name if '/' in name else 'tables/'+name)+'.csv'),**kw)
def cp(k,n):
    return [0 if not k else st.beta.ppf(.025,k,n-k+1),1 if n==k else st.beta.ppf(.975,k+1,n-k)]
def fmt(seq):return ' '.join(f'{x:.6g}' if isinstance(x,(float,np.floating)) else str(x) for x in seq)
def rate(k,n):return f'{k}/{n} '+fmt([k/n,*cp(k,n)]) if n else '0/0'
def ci(x):return np.quantile(x,[.025,.975],axis=0)
class Audit:
    def __init__(self,s):
        self.s=s;self.r=[];self.c=[]
    def check(self,item,ref,x,ok=None):
        if ok is None:
            try:ok=np.allclose(ref,x,rtol=1e-5,atol=1e-6,equal_nan=True)
            except (ValueError,TypeError):ok=np.array_equal(ref,x)
        def show(x):return fmt(x) if isinstance(x,(np.ndarray,list,tuple)) else str(x)
        self.r.append([self.s,item,show(ref),show(x),'matches' if ok else 'differs'])
    def unknown(self,item,ref,why):self.r.append([self.s,item,ref,why,'cannot be told'])
    def choice(self,item,x,v='descriptive'):
        self.c.append([self.s,item,x,v])
    def save(self,tag=None):
        for k,t in [('r',self.r),('c',self.c)]:
            with open((tag or self.s)+'.'+k,'w') as f:csv.writer(f).writerows(t)
def odds(sets): # conditional on # positives in each stratum and one case
    k,a,n=np.array(sets,float).T
    ok=(a>0)&(a<n);a,n=a[ok],n[ok];K=sum(k[ok])
    if not len(n):return [np.nan,0,np.inf]
    off=np.log(a/(n-a))
    from scipy.special import expit
    b=-60 if K==0 else 60 if K==len(n) else brentq(lambda z:expit(off+z).sum()-K,-60,60)
    def ll(z):return K*z-np.logaddexp(0,z+off).sum()
    def eq(z):return ll(z)-ll(b)+st.chi2.ppf(.95,1)/2
    return [0 if b==-60 else np.inf if b==60 else np.exp(b),np.exp(brentq(eq,-90,b)) if K else 0,np.exp(brentq(eq,b,90)) if K<len(n) else np.inf]
