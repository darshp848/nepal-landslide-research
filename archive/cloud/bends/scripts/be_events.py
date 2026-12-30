"""Step 3: the frozen rule on the three real slides, once. Refuses to run if code or library differ from the freeze."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hashlib,json; H=json.load(open("./work/work_bends/cache/freeze.json"))
for f,h in H["files"].items(): assert hashlib.sha256(open(f,"rb").read()).hexdigest()==h,f
from be_paper import *; import requests,io; from obspy import read,UTCDateTime as U; from scipy.signal import firwin
Z=pickle.load(open(C+"/lib.pkl","rb")); val=Z["valley"]; two=val<2; S2=Z["S"][np.repeat(two,len(VERS))]; nr=int(two.sum()); UA={"User-Agent":"bends-research-study/1.0 (non-commercial hazard study)"}
EV={"26 August, 02:52:10":("2026-08-26T02:52:10",0,28.288,85.527),"26 August, 05:59:10":("2026-08-26T05:59:10",0,28.288,85.527),"10 October, 22:37:40":("2026-10-10T22:37:40",1,28.5336,84.9345)}
LEAD=1500; out={}
def rec(net,s,cha,t):
    r=requests.get("https://service.iris.edu/fdsnws/dataselect/1/query",params=dict(net=net,sta=s,cha=cha,starttime=str(t-LEAD)[:23],endtime=str(t+420)[:23]),timeout=90,headers=UA); x=np.zeros((3,LEAD+400)); ok=[False]*3
    if r.status_code!=200: return x,ok
    st=read(io.BytesIO(r.content))
    for i,c in enumerate("ZNE"):
        q=st.select(channel="*"+c)
        if not len(q): continue
        q=q.copy().merge(method=1,fill_value=None); a=q[0]
        if np.ma.is_masked(a.data) or a.stats.npts<(LEAD+405)*a.stats.sampling_rate: continue
        fs=int(round(a.stats.sampling_rate)); y=a.data.astype(float); y-=y[:300*fs].mean(); h=firwin(8*fs+1,.4,fs=fs); y=np.convolve(y,h,"same")[::fs][:LEAD+400]
        if y[:300].std()==0: continue
        x[i]=sosfilt(SOS,y/SENS[s]); ok[i]=y.std()>2
    return x,ok
for n,(t,v,la,lo) in EV.items():
    t=U(t); X=[];K=[]
    for net,s,c in (("NK","KKN","BH?"),("IO","EVN","BH?"),("IN","SHL","HH?")): x,ok=rec(net,s,c,t); X.append(x); K+=ok
    X=np.vstack(X); comp=[i for i in range(9) if K[i]]; d=X[:,LEAD-PRE:LEAD+400]; d=np.pad(d,((0,0),(0,max(0,NT+PRE-d.shape[1])))); sg=X[:,LEAD-PRE-300:LEAD-PRE].std(1)
    print("\n"+n,"components used",[NAMES[i//3]+"ZNE"[i%3] for i in comp],"signal/noise to 180 s",[round(float(d[i,PRE:PRE+180].std()/sg[i]),1) for i in comp])
    M,A=judge(d[None],sg[None],np.zeros(1),S2,comp,nr); M=M[0];A=A[0]; vv=val[two]; ll=Z["ll"][two]
    for q,T in enumerate(TIMES):
        k=int(M[:,q].argmin()); b=[float(M[vv==w,q].min()) for w in (0,1)]; dist=np.hypot((ll[k,0]-lo)*np.cos(np.radians(la))*111.2,(ll[k,1]-la)*111.2); rank=np.argsort(M[:,q]); near=np.argmin(np.hypot((ll[:,0]-lo)*np.cos(np.radians(la)),ll[:,1]-la))
        print(T,"s answer",["Trishuli","Budhi Gandaki"][vv[k]],"RIGHT" if vv[k]==v else "wrong","best misfit T/B",[round(x,3) for x in b],"start off by",round(float(dist)),"km; mass 1e9 kg",round(float(A[k,q])*100),"; rank of the library route nearest the truth",int(np.where(rank==near)[0][0])+1)
    out[n]=dict(M=M,A=A,d=d,sg=sg,comp=comp,true=v)
pickle.dump(out,open(C+"/events.pkl","wb")); print("DONE")
