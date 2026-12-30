
"""Added after the events: why was EVN not used for 26 August 02:52, and what if it had been?"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *; import requests,io; from obspy import read,UTCDateTime as U; from scipy.signal import firwin
Z=pickle.load(open(C+"/lib.pkl","rb")); X=pickle.load(open(C+"/events.pkl","rb")); v2=Z["valley"][Z["valley"]<2]; S2=Z["S"][:v2.size*9]
for n,ts in (("26 August, 02:52:10","2026-08-26T02:52:10"),("26 August, 05:59:10","2026-08-26T05:59:10"),("10 October, 22:37:40","2026-10-10T22:37:40")):
    t=U(ts); r=requests.get("https://service.iris.edu/fdsnws/dataselect/1/query",params=dict(net="IO",sta="EVN",cha="BH?",starttime=str(t-1500)[:23],endtime=str(t+420)[:23]),timeout=90,headers={"User-Agent":"bends-research-study/1.0"})
    if r.status_code!=200: print(n,"EVN: no data",r.status_code); continue
    st=read(io.BytesIO(r.content)); print(n,[(q.stats.channel,round(q.stats.starttime-t),round(q.stats.endtime-t)) for q in st])
    x=X[n]; d=x["d"].copy(); sg=x["sg"].copy(); comp=[c for c in x["comp"] if c not in (3,4,5)]
    for i,c in enumerate("ZNE"):
        q=[a for a in st.select(channel="BH"+c) if a.stats.starttime<=t-60 and a.stats.endtime>=t+300]
        if not q: continue
        q=q[0]; lead=int(t-q.stats.starttime)
        if lead>1500: lead=1500
        q=q.slice(t-lead,t+400); fs=20; y=q.data.astype(float); y-=y[:lead*fs].mean(); y=np.convolve(y,firwin(8*fs+1,.4,fs=fs),"same")[::fs]; y=sosfilt(SOS,y/SENS["EVN"]); y=np.pad(y,(0,500)); d[3+i]=y[lead-PRE:lead-PRE+d.shape[1]]; k=min(300,max(30,lead-PRE-60)); sg[3+i]=y[lead-PRE-k:lead-PRE].std(); comp.append(3+i); print("  EVN",c,"lead s",lead,"noise window s",k,"signal/noise",round(float(d[3+i,PRE:PRE+180].std()/sg[3+i]),1))
    comp=sorted(comp); M,A=judge(d[None],sg[None],np.zeros(1),S2,comp,v2.size)
    for q,T in enumerate(TIMES): b=[round(100*float(1-M[0][v2==w,q].min()),1) for w in (0,1)]; print("  ",T,"s explained T/B",b,"answer",["Trishuli","Budhi Gandaki"][int(b[1]>b[0])])
print("DONE")
