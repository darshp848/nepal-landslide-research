
"""Added after the real events were seen (not part of the frozen test): why does the real shaking fit badly?"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; import pandas as pd
Z=pickle.load(open(C+"/lib.pkl","rb")); X=pickle.load(open(C+"/events.pkl","rb")); v2=Z["valley"][Z["valley"]<2]; S2=Z["S"][:v2.size*9]; ll=Z["ll"][:v2.size]; loc={"26 August, 02:52:10":(85.527,28.288),"26 August, 05:59:10":(85.527,28.288),"10 October, 22:37:40":(84.9345,28.5336)}; g=Grid(FN); Q=Quake(); rows=[]
for n,x in X.items():
    d=x["d"]; sg=x["sg"]; k=[c for c in x["comp"] if c<3]; far=[c for c in x["comp"] if c>=3]
    print("\n",n,"recorded peak um/s to 300 s",{NAMES[c//3]+"ZNE"[c%3]:round(1e6*abs(d[c,:320]).max(),3) for c in x["comp"]})
    near=np.argsort(np.hypot((ll[:,0]-loc[n][0])*98,(ll[:,1]-loc[n][1])*111))[:5]; pk=1e6*abs(S2.reshape(-1,9,9,440)[near]).max(-1); print("  library, 5 nearest routes, peak um/s for 45 million m3 (median over versions)",{NAMES[c//3]+"ZNE"[c%3]:round(float(np.median(pk[:,:,c])),3) for c in x["comp"]})
    for lab,comp in (("KKN channels only",k),("frozen set",x["comp"])):
        for sh,sl in ((0,"start as given"),(45,"start 45 s later")):
            if sh and n[0]!="1": continue
            M,A=judge(np.pad(d,((0,0),(0,0)))[None],sg[None],np.array([sh]),S2,comp,v2.size); M=M[0]
            for q,T in enumerate(TIMES): b=[1-M[v2==w,q].min() for w in (0,1)]; rows.append(dict(event=n,channels=lab,start=sl,seconds=int(T),answer=["Trishuli","Budhi Gandaki"][int(b[1]>b[0])],right=bool((b[1]>b[0])==x["true"]),explained_T=round(100*b[0],1),explained_B=round(100*b[1],1),volume=round(float(A[0][M[:,q].argmin(),q])*1e11/2200/1e6)))
T=pd.DataFrame(rows); T.to_csv("./work/results/bends/bends_events_extra.csv",index=False); print(T.to_string())
print("DONE")
