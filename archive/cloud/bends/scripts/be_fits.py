"""For the figure only: the library shaking that fits each real record best at 180 s, one for each valley."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *
Z=pickle.load(open(C+"/lib.pkl","rb")); X=pickle.load(open(C+"/events.pkl","rb")); vv=np.repeat(Z["valley"][Z["valley"]<2],len(VERS)); S=Z["S"][:vv.size]; o={}
for n,x in X.items():
    c=x["comp"]; m,a,s=match(np.ascontiguousarray(x["d"][c]),x["sg"][c],np.ascontiguousarray(S[:,c]),TIMES,SHIFTS,PRE); f={}
    for w in (0,1):
        k=int(np.where(vv==w,m[:,3],9).argmin()); y=np.zeros((9,NT+PRE)); h=int(s[k,3]); q=S[k]*a[k,3]
        y[:,max(0,h):NT+PRE+min(0,h)]=q[:,max(0,-h):NT+PRE-max(0,h)]; f[w]=(y,1-float(m[k,3]))
    o[n]=dict(d=x["d"],comp=c,fit=f,true=x["true"])
pickle.dump(o,open(C+"/fits.pkl","wb")); print("DONE")
